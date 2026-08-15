#!/usr/bin/env python3
"""
Reciprocity — a subscription social network prototype where attention has to be
earned before it can be spent.

The core idea, and how it differs from Snapchat / Instagram / Telegram:
  - You cannot post for free. Posting costs "voice tokens".
  - You earn voice tokens by *listening*: genuinely engaging with other
    people's posts for a minimum amount of time (simulated here as a short
    real-time pause, standing in for "actually read/watched this").
  - The feed ranks posts using each author's reciprocity score — how much
    they've listened to others — not just raw like/view counts. Broadcasting
    without ever listening gets you buried.
  - Paid tiers don't buy visibility outright; they raise your passive token
    allowance and your feed-reach multiplier, so subscribers can sustain a
    bigger presence without doing all their listening manually every day.

This script simulates the whole product loop locally (accounts, posting,
listening, subscriptions, monthly billing) so you can try the mechanic and
see how subscription revenue (MRR) would accumulate as an operator.

Usage:
    python income_generator.py signup alice
    python income_generator.py feed
    python income_generator.py post alice "hello world"
    python income_generator.py listen alice 1
    python income_generator.py subscribe alice plus
    python income_generator.py stats alice
    python income_generator.py advance-month
    python income_generator.py revenue

State is persisted to data/state.json next to this script.
"""
import argparse
import json
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "state.json")

TIERS = {
    "free": {"price": 0.0, "monthly_tokens": 5, "reach_multiplier": 1.0},
    "plus": {"price": 4.99, "monthly_tokens": 20, "reach_multiplier": 1.5},
    "pro": {"price": 14.99, "monthly_tokens": 100, "reach_multiplier": 2.5},
}
POST_COST = 1
LISTEN_REWARD = 1
LISTEN_MIN_SECONDS = 2

DEMO_USERS = ["nova", "raymond", "iris", "quinn", "delphine"]
DEMO_TIERS = ["free", "plus", "pro", "plus", "free"]
DEMO_POSTS = [
    ("nova", "Shipped the first version of my zine today."),
    ("raymond", "Unpopular opinion: most feeds are just noise wearing a costume."),
    ("iris", "Spent an hour actually reading replies instead of skimming. Wild concept."),
    ("quinn", "Working on a small synth patch, will share a clip soon."),
    ("delphine", "Reciprocity is a good filter for who's worth following."),
]


def load_state():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    state = {
        "month": 0,
        "users": {},
        "posts": [],
        "next_post_id": 1,
        "revenue_history": [],
        "seeded": False,
    }
    seed_demo(state)
    return state


def save_state(state):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w") as f:
        json.dump(state, f, indent=2)


def seed_demo(state):
    if state["seeded"]:
        return
    for name, tier in zip(DEMO_USERS, DEMO_TIERS):
        ensure_user(state, name, tier=tier)
    for author, text in DEMO_POSTS:
        state["posts"].append({
            "id": state["next_post_id"],
            "author": author,
            "text": text,
            "listens": 0,
            "month_posted": state["month"],
        })
        state["next_post_id"] += 1
    state["seeded"] = True


def ensure_user(state, username, tier="free"):
    if username not in state["users"]:
        state["users"][username] = {
            "tier": tier,
            "tokens": TIERS[tier]["monthly_tokens"],
            "reciprocity_score": 0,
            "month_joined": state["month"],
        }
    return state["users"][username]


def cmd_signup(state, args):
    if args.username in state["users"]:
        print(f"'{args.username}' already exists.")
        return
    ensure_user(state, args.username)
    print(f"Welcome, {args.username}. Free tier: {TIERS['free']['monthly_tokens']} tokens/month.")


def post_score(state, post):
    author = state["users"].get(post["author"], {"reciprocity_score": 0, "tier": "free"})
    reach = TIERS[author["tier"]]["reach_multiplier"]
    return post["listens"] * (1 + author["reciprocity_score"] / 10) * reach


def cmd_feed(state, args):
    if not state["posts"]:
        print("No posts yet.")
        return
    ranked = sorted(state["posts"], key=lambda p: post_score(state, p), reverse=True)
    print(f"{'ID':<4}{'Author':<12}{'Score':<8}{'Text'}")
    for p in ranked[:args.limit]:
        print(f"{p['id']:<4}{p['author']:<12}{post_score(state, p):<8.1f}{p['text']}")


def cmd_post(state, args):
    user = ensure_user(state, args.username)
    if user["tokens"] < POST_COST:
        print(f"'{args.username}' has {user['tokens']} tokens, needs {POST_COST}. "
              f"Listen to some posts first, or subscribe for a bigger allowance.")
        return
    user["tokens"] -= POST_COST
    state["posts"].append({
        "id": state["next_post_id"],
        "author": args.username,
        "text": args.text,
        "listens": 0,
        "month_posted": state["month"],
    })
    state["next_post_id"] += 1
    print(f"Posted (#{state['next_post_id'] - 1}). {args.username} now has {user['tokens']} tokens.")


def cmd_listen(state, args):
    post = next((p for p in state["posts"] if p["id"] == args.post_id), None)
    if post is None:
        print(f"No post with id {args.post_id}.")
        return
    if post["author"] == args.username:
        print("You can't earn tokens listening to your own post.")
        return
    listener = ensure_user(state, args.username)
    print(f"Listening to #{post['id']} by {post['author']}...")
    time.sleep(LISTEN_MIN_SECONDS)
    post["listens"] += 1
    listener["tokens"] += LISTEN_REWARD
    listener["reciprocity_score"] += 1
    print(f"+{LISTEN_REWARD} token. {args.username} now has {listener['tokens']} tokens "
          f"and a reciprocity score of {listener['reciprocity_score']}.")


def cmd_subscribe(state, args):
    if args.tier not in TIERS:
        print(f"Unknown tier '{args.tier}'. Choose from: {', '.join(TIERS)}.")
        return
    user = ensure_user(state, args.username)
    old_tier = user["tier"]
    user["tier"] = args.tier
    price = TIERS[args.tier]["price"]
    print(f"{args.username}: {old_tier} -> {args.tier} (${price:.2f}/month, "
          f"effective next billing cycle via advance-month).")


def cmd_advance_month(state, args):
    state["month"] += 1
    mrr = 0.0
    counts = {tier: 0 for tier in TIERS}
    for username, user in state["users"].items():
        tier = user["tier"]
        counts[tier] += 1
        mrr += TIERS[tier]["price"]
        user["tokens"] = min(user["tokens"] + TIERS[tier]["monthly_tokens"], 500)
    state["revenue_history"].append({"month": state["month"], "mrr": round(mrr, 2)})
    print(f"--- Month {state['month']} billed ---")
    for tier in TIERS:
        print(f"  {tier:<6}: {counts[tier]} subscriber(s) x ${TIERS[tier]['price']:.2f}")
    print(f"  MRR this month : ${mrr:.2f}")
    print(f"  Projected ARR  : ${mrr * 12:.2f}")


def cmd_revenue(state, args):
    mrr = sum(TIERS[u["tier"]]["price"] for u in state["users"].values())
    counts = {tier: sum(1 for u in state["users"].values() if u["tier"] == tier) for tier in TIERS}
    print(f"Current month: {state['month']}")
    for tier in TIERS:
        print(f"  {tier:<6}: {counts[tier]} subscriber(s) x ${TIERS[tier]['price']:.2f}")
    print(f"  Current MRR    : ${mrr:.2f}")
    print(f"  Projected ARR  : ${mrr * 12:.2f}")
    if state["revenue_history"]:
        print("\nHistory:")
        for entry in state["revenue_history"]:
            print(f"  Month {entry['month']:<3}: ${entry['mrr']:.2f} MRR")


def cmd_stats(state, args):
    user = state["users"].get(args.username)
    if user is None:
        print(f"No such user '{args.username}'. Run 'signup {args.username}' first.")
        return
    print(f"{args.username}")
    print(f"  tier              : {user['tier']} (${TIERS[user['tier']]['price']:.2f}/month)")
    print(f"  tokens            : {user['tokens']}")
    print(f"  reciprocity score : {user['reciprocity_score']}")
    print(f"  joined month      : {user['month_joined']}")


def build_parser():
    parser = argparse.ArgumentParser(description="Reciprocity — earn attention before you spend it.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("signup", help="Create a new account")
    p.add_argument("username")
    p.set_defaults(func=cmd_signup)

    p = sub.add_parser("feed", help="Show the ranked feed")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(func=cmd_feed)

    p = sub.add_parser("post", help="Post something (costs tokens)")
    p.add_argument("username")
    p.add_argument("text")
    p.set_defaults(func=cmd_post)

    p = sub.add_parser("listen", help="Listen to a post to earn tokens")
    p.add_argument("username")
    p.add_argument("post_id", type=int)
    p.set_defaults(func=cmd_listen)

    p = sub.add_parser("subscribe", help="Change subscription tier")
    p.add_argument("username")
    p.add_argument("tier", choices=list(TIERS))
    p.set_defaults(func=cmd_subscribe)

    p = sub.add_parser("advance-month", help="Bill all subscribers and refill token allowances")
    p.set_defaults(func=cmd_advance_month)

    p = sub.add_parser("revenue", help="Show current MRR/ARR and revenue history")
    p.set_defaults(func=cmd_revenue)

    p = sub.add_parser("stats", help="Show one user's account stats")
    p.add_argument("username")
    p.set_defaults(func=cmd_stats)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    state = load_state()
    args.func(state, args)
    save_state(state)


if __name__ == "__main__":
    main()
