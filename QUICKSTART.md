# Quickstart

Lock down your EVM and Solana wallets in about 60 seconds. Everything runs read-only by default and never touches seed phrases or private keys.

## 1. Install in One Command

Replace `<your-github-username>/wallet-hygiene` with your fork or published repository slug:

```bash
npx skills add <your-github-username>/wallet-hygiene
```

If you use Claude Code plugins instead:

```text
/plugin marketplace add <your-github-username>/wallet-hygiene
/plugin install wallet-hygiene@wallet-hygiene
```

## 2. Check One Wallet

Paste your public address (`0x...` for EVM or base58 for Solana) into your agent chat:

```text
Run a wallet-checkup on 0x71C7656EC7ab88b098defB751B7401B5f6d8976F
```

```text
Run a wallet-checkup on 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU
```

The agent will walk through approvals/delegations, map active and idle protocol positions, score each protocol with `is-protocol-safe`, check for common traps (EIP-7702 sweepers, deprecated pools, empty Solana ATAs), and print a short action list with direct links.

## 3. Check a Batch of Wallets

You can paste a list directly in chat or save a local file named `wallets.local.txt` (already ignored by `.gitignore`):

```text
# EVM
main-evm: 0x71C7656EC7ab88b098defB751B7401B5f6d8976F
arb-farm: 0xAb5801a7D398351b8bE11C439e05C5B3259aeC9B

# Solana
sol-hot: 7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU
```

Then ask your agent:

```text
Run a wallet-checkup on all addresses in wallets.local.txt
```

Malformed lines emit a warning and are skipped so one typo never blocks the rest of the batch.

## 4. Audit a Single Protocol Before Depositing

Call `is-protocol-safe` directly whenever you want a quick check on a lending market, DEX, bridge, or yield vault:

```text
Run is-protocol-safe on Aave V3 (Ethereum)
```

```text
Is this Solana yield protocol safe to hold idle funds in? <protocol name or URL>
```

It returns one of four verdicts (`LOW RISK`, `MID RISK`, `HIGH RISK`, or `CRITICAL`) based on TVL, protocol age, audit count, bug bounty coverage, fork/deployment risk, deprecation status, and recent 2025–2026 exploit patterns.

## 5. Optional: Read Public Addresses from Local Chrome

This feature is **off by default**. Your agent will never inspect Chrome, browser profiles, or extensions unless you explicitly ask for it and approve the action.

If you want the agent to collect public addresses from your open MetaMask, Rabby, or Phantom UI without copying them manually:

1. Unlock your wallet extension yourself if needed (never share your password or seed phrase with the agent).
2. Explicitly ask the agent to read only the visible public addresses from Chrome and confirm when prompted.
3. Review the extracted address list before running `wallet-checkup`.

## 6. Safe Revoking Habits

- **Bookmark `revoke.cash`.** Always verify the URL before connecting your wallet or signing a revoke transaction.
- **Never revoke gas-token scam airdrops.** Spam tokens or fake claim NFTs often sit on contracts designed to bait you into calling `approve` or interacting with a drainer. Leave spam NFTs and worthless airdrop dust alone.
- **Never send gas to a sweeper-compromised wallet.** If an address has a leaked private key or an unauthorized EIP-7702 delegation attached, an automated sweeper will drain any ETH or SOL you send within seconds. Treat that address as burned and stop funding it.
- **Separate hot and cold custody.** Keep only active spending funds in browser wallets; keep long-term holdings in a hardware wallet or multisig with zero DeFi approvals.
