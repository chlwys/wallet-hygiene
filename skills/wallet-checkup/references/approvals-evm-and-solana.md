# Approvals and Delegations: EVM and Solana

Default rule: **revoke by default**, ranked by urgency. Any allowance or delegate not required for an active position or imminent transaction should be revoked—with one strict exception for gas-drain scam tokens below.

## Ranking Approvals by Protocol Risk and Urgency

Rank every lingering ERC-20 allowance, NFT `setApprovalForAll`, Permit2 sub-spender, Solana ATA delegate, and EIP-7702 delegation using the same protocol safety tiers as `is-protocol-safe` (`LOW_RISK`, `MID_RISK`, `HIGH_RISK`, `CRITICAL`), combined with live asset exposure. Use `scripts/urgency_score.py` to compute a **Total Urgency Score (`0–100`)** and group revocations from highest to lowest urgency in one concise table.

| Urgency | Trigger Criteria | Required Action |
| :--- | :--- | :--- |
| **`CRITICAL`** | Exploited/malicious spender (`CRITICAL`), unexpected EIP-7702 delegation, Token-2022 Permanent Delegate, OR any `HIGH_RISK` / `UNKNOWN` / deprecated spender with **active tokens or NFTs at risk right now**. | **Revoke NOW** *(or Exit / sell NOW for permanent delegates)* |
| **`HIGH`** | Spender protocol rated `HIGH_RISK` or `UNKNOWN` (deprecated legacy contract like `Blur (old)`, `GMX V1`, `Quixotic`, small TVL `<$10M`, custom-deployment fork, Stage-0 small L2) even at `$0` balance (re-use hazard); OR unlimited approval on active value (`>=$10` or NFTs) to a `MID_RISK` protocol. | **Revoke NOW** |
| **`MID`** | Stale `MID_RISK` spender (established DEX, router, bridge, or Permit2) at `$0`, OR unlimited `LOW_RISK` approval on `>=$100` / NFTs not actively needed. | **Revoke soon** |
| **`LOW`** | Blue-chip `LOW_RISK` spender (e.g., Aave V3, Sky, active OpenSea Seaport) with `$0` or tiny leftover exposure. | **Still revoke (good practice)** |
| **`SKIP`** | Unsolicited scam/airdrop token where calling `approve(0)` risks draining `$50–$100+` in gas. | **Do NOT revoke (gas scam)** |

### Total Wallet Urgency Score (`0–100`)

Combine approval risk, `is-protocol-safe` position risk, and extra health flags into one wallet-level urgency score:

- **`75–100` (`CRITICAL` — Act NOW):** Active exposure to risky/compromised spenders, EIP-7702 unexpected delegation, sweeper signs, or non-dust funds in a `CRITICAL` protocol.
- **`50–74` (`HIGH` — Act today):** `HIGH` approvals (bad/deprecated/unknown spenders), non-dust funds in `HIGH_RISK` protocols, or heavy approval debt.
- **`25–49` (`MID` — Clean up soon):** `MID` approvals, idle DEX/LP positions, or routine custody/rent cleanup.
- **`0–24` (`LOW` — Routine cleanup):** Clean wallet or `LOW` zero-balance approvals only (still revoke leftovers as good practice).

> **Rotation rule:** If an old EOA has dozens of stale L1 approvals (`>=30`) and modest liquid funds, migrating assets to a fresh wallet is often cheaper and safer than paying gas for every individual revoke.

---

## Critical Warning: Gas-Token Revoke Scams

Never tell the user to revoke obvious unsolicited scam or airdrop tokens, especially on **BNB Chain** or chains without EIP-3529 gas refund limits.

- Malicious token contracts can implement `approve(spender, 0)` to consume massive gas or execute side-effect mint/burn loops, costing **\$50–\$100+ in gas** per revoke.
- **Rule**: Always inspect the gas estimate before confirming a revoke transaction. If an approval belongs to an unknown spam token or shows an abnormally high gas estimate, leave it unrevoked and hide the token in the wallet UI.

---

## EVM Approvals and Delegations

### Primary Tool: Revoke.cash (Strictly EVM-Only)

- **URL**: `https://revoke.cash/address/<address>?chainId=<id>`
- **Coverage**: Active and maintained across 70–100+ EVM chains. **Does not support Solana.**
- **Notes**: Revoke.cash has **no public REST API**. Its legacy open-source browser extension was archived in March 2026 and replaced by **Revoke Sidekick** (April 2026).

| Surface | What to Inspect | Triage Guidance |
| :--- | :--- | :--- |
| ERC-20 allowances | Unlimited (`type(uint256).max`) or stale spender approvals | Revoke any router, bridge, or dApp not actively used now. |
| ERC-721 / ERC-1155 `setApprovalForAll` | OpenSea Seaport, Blur, legacy Blur, older marketplaces | Revoke unused marketplaces and any legacy/deprecated contracts immediately. |
| **Uniswap Permit2** | `0x000000000022D473030F116dDEE9F6B43aC78BA3` + sub-spenders | Revoking the ERC-20 allowance to Permit2 is not enough on its own if sub-spender permissions remain active; inspect and revoke Permit2 sub-spenders directly in Revoke.cash. |
| **EIP-7702 EOA Delegations** | Revoke.cash **Delegations** tab | Flag any unexpected contract delegated to the EOA immediately (see `portfolio-and-health-checks.md`). |
| **EIP-2612 Off-Chain Permits** | Signed off-chain permit messages | **Invisible on-chain until redeemed.** If a user suspects they signed a phishing permit, advance the token nonce (if supported) or move funds to a fresh wallet. |

### Optional Read-Only EVM APIs and RPC Checks

Use these when automating read-only triage before handing the user clickable Revoke.cash links:

1. **GoPlus Security API** (read-only):
   - ERC-20: `GET https://api.gopluslabs.io/api/v2/token_approval_security/{chainId}?addresses=<wallet>`
   - ERC-721: `GET https://api.gopluslabs.io/api/v2/nft721_approval_security/{chainId}?addresses=<wallet>`
   - ERC-1155: `GET https://api.gopluslabs.io/api/v2/nft1155_approval_security/{chainId}?addresses=<wallet>`
2. **Direct JSON-RPC**:
   - `eth_getLogs` for `Approval` / `ApprovalForAll` events followed by `eth_call` (`allowance(owner, spender)` / `isApprovedForAll(owner, operator)`) to confirm current non-zero state.
   - `eth_getCode` on the wallet address itself: an EOA should return `0x`. A `0xef0100` prefix + 20-byte address indicates an active EIP-7702 delegation.
3. **DeBank Approvals tab**: `https://debank.com/profile/<address>` (useful visual cross-check; Cloudflare blocks naive scrapers).

---

## Solana Approvals and Authorities

Disconnecting a dApp inside Phantom or Backpack **only removes UI site permission—it does NOT revoke on-chain token delegates.**

### What Can Be Delegated on Solana

| Mechanism | Program / Scope | Revocable by Holder? |
| :--- | :--- | :--- |
| Per-ATA `delegate` & `delegatedAmount` | SPL Token (`TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`) & Token-2022 (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`) | Yes |
| `SetAuthority` / `CloseAccount` | Account owner or close authority on token accounts | Only if holder still controls current authority |
| Stake / Withdraw authorities | Native SOL stake accounts | Yes, if holder holds withdraw/staker authority |
| **Token-2022 Permanent Delegate** | Set at the **mint level** by the token issuer | **No.** Holders cannot revoke it; only mitigation is to exit/sell or avoid holding the token. |

### Read-Only Solana RPC Check

Query `getParsedTokenAccountsByOwner` with `encoding: "jsonParsed"` for both `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` and `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "getParsedTokenAccountsByOwner",
  "params": [
    "<SOLANA_WALLET_ADDRESS>",
    { "programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA" },
    { "encoding": "jsonParsed" }
  ]
}
```

Inspect each returned account's `account.data.parsed.info`:
- Flag any non-null `info.delegate` and non-zero `info.delegatedAmount`.
- Flag `info.closeAuthority` if set to an unfamiliar address.
- Flag `info.tokenAmount.uiAmount == 0` with no active use as an empty ATA candidate for rent recovery.

### Trusted Solana Revoke Tools

| Tool | URL / Command | Notes |
| :--- | :--- | :--- |
| **Famous Fox Revoker** | `https://famousfoxes.com/revoke` | Web UI for inspecting and revoking SPL delegates. |
| **Sol Incinerator** | `https://sol-incinerator.com` | Revokes delegates, burns spam NFTs/tokens, and closes empty ATAs to reclaim **~0.002 SOL** rent per account. |
| **Solflare** | Built-in **Spending Approvals** view | Native approval inspection for Solflare users. |
| **Solana CLI (SPL Token)** | `spl-token revoke <TOKEN_ACCOUNT>` | Revokes delegate on a standard SPL token account. |
| **Solana CLI (Token-2022)** | `spl-token revoke <TOKEN_ACCOUNT> --program-id TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb` | Required `--program-id` flag for Token-2022 accounts. |
