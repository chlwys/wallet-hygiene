# Wallet Checkup Report Template

Keep the final report short, scannable, and action-first. Omit empty boilerplate, quote only sanitized asset/protocol names, and always use this exact 5-section order:

1. **Verdict** (1–2 sentences: overall risk level + biggest finding)
2. **Do This First** (numbered top 1–3 concrete actions in plain English)
3. **Approvals to Revoke** (grouped by chain/wallet, with exact clickable links and explicit gas-scam skips)
4. **Where Your Money & NFTs Are** (liquid tokens, active DeFi positions + `is-protocol-safe` verdicts, and NFTs/cNFTs)
5. **Extra Health Checks** (compact pass/flag checklist covering EIP-7702, sweeper signs, custody tiering, deprecated pools, bridge/stablecoin risk, ATA rent, and spam/poisoning)

---

## Example 1: Single EVM Wallet

```markdown
## Wallet Checkup: `0x1234...abcd` (Main Hot Wallet)

### Verdict
**Medium Risk — Clean up 4 stale approvals and exit 1 deprecated pool.** No EIP-7702 delegation or sweeper activity was found, but you still have unlimited USDC approvals on two unused routers and funds sitting in GMX V1 (deprecated July 2025).

### Do This First
1. **Revoke 4 unused EVM approvals** on Arbitrum and Ethereum using the Revoke.cash links below (skip the unsolicited `AIRDROP-CLAIM` token on BNB Chain—likely a gas-drain trap).
2. **Withdraw from GMX V1** on Arbitrum (sunset protocol) and move idle savings above your daily spending limit to a hardware wallet or Safe multisig.
3. **Verify Permit2 sub-spenders** inside Revoke.cash on Base (`0x000000000022D473030F116dDEE9F6B43aC78BA3`).

### Approvals to Revoke
- **Ethereum**: [Open Revoke.cash (Chain 1)](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=1)
  - Revoke: Unlimited `USDC` to Legacy Router (`0xaaaa...1111`), `setApprovalForAll` on Legacy NFT Market (`0xbbbb...2222`).
- **Arbitrum**: [Open Revoke.cash (Chain 42161)](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=42161)
  - Revoke: Unlimited `WETH` to Old Bridge (`0xcccc...3333`).
- **Base**: [Open Revoke.cash (Chain 8453)](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=8453)
  - Inspect & revoke stale **Permit2** sub-spenders if not actively swapping there.
- **BNB Chain (Skip Warning)**: [Open Revoke.cash (Chain 56)](https://revoke.cash/address/0x123400000000000000000000000000000000abcd?chainId=56)
  - **Do NOT revoke** `AIRDROP-CLAIM [redacted-url]`—unsolicited spam token; revoking may burn $50–$100+ in gas. Hide it in your wallet UI.

### Where Your Money & NFTs Are
- **Portfolio views**: [DeBank](https://debank.com/profile/0x123400000000000000000000000000000000abcd) | [Zerion](https://app.zerion.io/0x123400000000000000000000000000000000abcd/overview) | [Blockscout (ETH)](https://eth.blockscout.com/address/0x123400000000000000000000000000000000abcd)
- **Active Protocols (`is-protocol-safe`)**:
  - **Aave v3 (Arbitrum)** — Supply/Borrow — `LOW RISK` (`Keep`; monitor health factor).
  - **GMX V1 (Arbitrum)** — Legacy GLP/Vault — `HIGH RISK` (`Exit Urgently`; deprecated Jul 2025).
- **NFTs**: 2 verified collections on Ethereum; 3 spam NFTs hidden (ignore).

### Extra Health Checks
- **EIP-7702 Delegation**: Clear (`eth_getCode` = `0x`, Delegations tab empty).
- **Sweeper Bot Signs**: None observed.
- **Custody Tiering**: Flagged — significant long-term holdings sit in a browser hot wallet; move cold funds to a hardware wallet or Safe.
- **Bridge / Stablecoin Risk**: Moderate USDC/USDT split; check `stablecoins.llama.fi` and L2BEAT before holding non-canonical bridged tokens.
- **Off-Chain Permits (EIP-2612)**: Cannot be seen on-chain until redeemed; if you suspect a bad signature, rotate to a fresh address.
```

---

## Example 2: Multi-Wallet Batch (EVM + Solana)

```markdown
## Batch Wallet Checkup (2 Wallets)

### Verdict
**Action Needed on Solana Hot Wallet; Vault EVM Clean.** Your Solana wallet (`7xK9...mP2q`) has 2 active SPL delegates and 14 empty token accounts locking ~0.028 SOL, plus a stale Raydium AMM V3 LP position. Your EVM vault (`0x9999...eeee`) has zero active approvals.

### Do This First
1. **Revoke 2 Solana token delegates** on `7xK9...mP2q` via [Famous Fox Revoker](https://famousfoxes.com/revoke) or [Sol Incinerator](https://sol-incinerator.com) (disconnecting Phantom/Backpack does not clear on-chain delegates).
2. **Exit Raydium AMM V3** position on `7xK9...mP2q` (deprecated June 2026) and claim pending rewards.
3. **Close 14 empty Solana token accounts** via [Sol Incinerator](https://sol-incinerator.com) to reclaim ~0.028 SOL in rent.

### Approvals to Revoke
1. **EVM Vault (`0x9999...eeee`)** — *No revokes needed*
   - Links: [Revoke.cash (ETH)](https://revoke.cash/address/0x999900000000000000000000000000000000eeee?chainId=1) | [Revoke.cash (Base)](https://revoke.cash/address/0x999900000000000000000000000000000000eeee?chainId=8453)
2. **Solana Hot (`7xK9...mP2q`)** — *2 active delegates*
   - Links: [Famous Fox Revoker](https://famousfoxes.com/revoke) | [Sol Incinerator](https://sol-incinerator.com) (note: Revoke.cash is EVM-only and does not support Solana)
   - Revoke delegate on `USDC` ATA (`spl-token revoke <ATA>`) and `JUP` ATA.
   - Warning: Wallet holds 1 Token-2022 asset with a **Permanent Delegate** at the mint level; you cannot revoke it—sell or exit if you do not trust the issuer.

### Where Your Money & NFTs Are
- **EVM Vault (`0x9999...eeee`)**: [DeBank](https://debank.com/profile/0x999900000000000000000000000000000000eeee) | [Zerion](https://app.zerion.io/0x999900000000000000000000000000000000eeee/overview)
  - Liquid ETH + stETH — `LOW RISK` (`Keep` per `is-protocol-safe`; verify canonical L1/L2 holdings).
- **Solana Hot (`7xK9...mP2q`)**: [Jupiter Portfolio](https://jup.ag/portfolio/7xK9000000000000000000000000000000000000mP2q) | [Solscan](https://solscan.io/account/7xK9000000000000000000000000000000000000mP2q) | [Magic Eden](https://magiceden.io/u/7xK9000000000000000000000000000000000000mP2q) | [Tensor](https://www.tensor.trade/portfolio/7xK9000000000000000000000000000000000000mP2q)
  - **Raydium AMM V3** — Legacy LP — `HIGH RISK` (`Exit Urgently`; deprecated Jun 2026).
  - **Kamino Lend** — USDC Supply — `MID RISK` (`Monitor / Trim` per `is-protocol-safe`; check program upgrade authority).
  - **NFTs / cNFTs**: Checked via Magic Eden / Tensor / Helius DAS (`getAssetsByOwner`): 4 regular NFTs, 2 legitimate cNFTs, 5 spam cNFTs (hide only).

### Extra Health Checks
- **EIP-7702 & Sweeper Signs**: Clear across both wallets.
- **Custody Tiering**: Good separation between EVM Vault and Solana Hot; add a Squads multisig if Solana holdings grow.
- **Solana ATA Rent**: 14 empty ATAs ready to close (~0.028 SOL recoverable).
- **Address Poisoning**: 1 lookalike transfer found in EVM history—always verify full addresses before sending.
```
