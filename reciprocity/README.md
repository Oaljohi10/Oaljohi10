# Reciprocity

A command-line prototype of a subscription social network built around one
rule: **you have to listen before you can talk.**

## Why this isn't just another Snapchat/Instagram/Telegram

Those apps let anyone broadcast for free and rank content by raw engagement,
which rewards volume and outrage over genuine give-and-take. Reciprocity
flips that:

- **Posting costs a token.** You start with a small free allowance.
- **Listening earns tokens.** "Listening" means spending real time on
  someone else's post (simulated here as a short pause) — not a driveby
  like. Every listen also raises your *reciprocity score*.
- **The feed ranks by reciprocity, not just popularity.** An account that
  only ever posts and never listens gets buried, even if its posts get
  views, because its author reciprocity score stays at zero.
- **Subscriptions buy sustainability, not visibility.** `Plus` and `Pro`
  tiers give a bigger passive token allowance and a feed-reach multiplier,
  so active, reciprocal users can keep up a bigger presence — but a paid
  account that never listens still ranks low.

## Where the monthly income comes in

This script also simulates the business side: `subscribe` puts an account
on a paid tier, and `advance-month` runs a billing cycle across every
account, printing the resulting MRR (monthly recurring revenue) and
projected ARR. `revenue` shows the current numbers plus history. That's the
"monthly income generator" part — a small model of how this product would
earn recurring revenue for its operator as subscribers accumulate.

## Running it

No dependencies beyond the Python 3 standard library.

```bash
cd reciprocity
python3 income_generator.py feed                 # seeded demo feed
python3 income_generator.py signup me
python3 income_generator.py listen me 1           # earn a token by listening to post #1
python3 income_generator.py post me "hello"       # spend a token to post
python3 income_generator.py subscribe me plus     # go paid ($4.99/mo)
python3 income_generator.py stats me
python3 income_generator.py advance-month         # bill everyone, refill allowances
python3 income_generator.py revenue               # see MRR / ARR
```

State (accounts, posts, revenue history) persists between runs in
`data/state.json` (git-ignored). Delete that file to reset the simulation,
including the seeded demo accounts.

## Commands

| Command | Description |
|---|---|
| `signup <username>` | Create a free-tier account |
| `feed [--limit N]` | Show posts ranked by reciprocity-weighted score |
| `post <username> <text>` | Post (costs 1 token) |
| `listen <username> <post_id>` | Listen to a post (earns 1 token + reciprocity) |
| `subscribe <username> <free\|plus\|pro>` | Change subscription tier |
| `advance-month` | Bill all subscribers, refill allowances, print MRR/ARR |
| `revenue` | Show current MRR/ARR and month-by-month history |
| `stats <username>` | Show one account's tier, tokens, and reciprocity score |

## Pricing

| Tier | Price | Monthly tokens | Reach multiplier |
|---|---|---|---|
| Free | $0 | 5 | 1.0x |
| Plus | $4.99 | 20 | 1.5x |
| Pro | $14.99 | 100 | 2.5x |
