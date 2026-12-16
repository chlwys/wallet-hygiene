# Protocol Safety Rubric

Use this rubric alongside live signals and [recent-hacks-2025-2026.md](recent-hacks-2025-2026.md). Automated metrics produce a preliminary tier; the agent inspects the exact contract version, chain, upgrade keys, and context to make the final decision and issue one concrete action.

## Risk Tiers and Required Actions

| Tier | Criteria (All or Triggering Conditions) | Default Action |
|---|---|---|
| `LOW RISK` | Very large TVL (>=$500M) **AND** long operating history (>=730 days / 2+ years) **AND** still actively used on the current maintained version, with zero red flags, zero caution flags, and active user participation (not idle). | `Keep` |
| `MID RISK` | Mid-sized TVL ($10M-$500M), moderate age (90-729 days), DEX/LP/yield/perps/bridge category complexity, clean upstream fork without custom deployment/math changes, Stage-0 L2 with >=$100M TVL, upgradeable Solana program on an otherwise established protocol, moderate 7d TVL drop (-15% to -35%), or missing live metrics. | `Monitor / Trim` (or `Exit Idle Funds` if unused) |
| `HIGH RISK` | Small TVL (<$10M), new deployment (<90 days), random/obscure chain or Stage-0 L2 with <$100M TVL, fork with custom deployment scripts or modified math/proxies, deprecated legacy version left live, unverified code / 0 public audits, mutable admin/upgrade keys without timelock, 1-of-1 bridge verifier/DVN, flash-loanable or dual-rate oracle, or severe 7d TVL flight (<=-35%). | `Exit Urgently` |
| `CRITICAL / DO NOT USE` | Active exploit, confirmed rug, dead adapter (`deadAdapters.json`), shut-down protocol, honeypot or permanent-delegate scam mint, or hijacked admin/multisig/frontend. | `Exit Urgently` |

### Mandatory Action Overrides

- **Idle / Historical Positions (`Exit Idle Funds`):** If the user used a protocol in the past and is no longer actively managing it, flag it to withdraw idle funds even if the protocol itself is `MID RISK` or `LOW RISK` on paper. Forgotten capital in old pools is exposed to silent deprecation, governance changes, and delayed exploit discovery.
- **Version Separation (`Exit Urgently`):** Never inherit `LOW RISK` from a parent brand onto an older deprecated version (e.g., GMX V1 vs. V2, Raydium AMM V3 vs. V4/CLMM, Abracadabra Cauldron V4). Check the exact deployed address or Solana program ID.
- **Missing Metrics (`MID RISK` minimum):** If TVL or deployment age cannot be verified, never rate `LOW RISK`. State what is missing and treat as `MID RISK` (or `HIGH RISK` if unverified code or unknown team/chain).

## Detailed Evaluation Axes

### 1. Scale, Longevity, and Active Usage
- **Blue-chip threshold (`LOW RISK` candidate):** >=$500M TVL, >=2 years live without unmitigated exploits, sustained daily usage, and active maintenance (examples: Aave V3, Sky / MakerDAO, Lido on Ethereum mainnet).
- **Small TVL (`HIGH RISK`):** <$10M TVL ("a few million dollars max"). Small protocols lack battle-testing, attract weaker audit coverage, and often shut down permanently after a single $5M-$10M exploit (e.g., Bunni V2, zkLend, ResupplyFi).
- **TVL flight:** A 7-day drop of 15%-35% warrants caution (`Monitor / Trim`); >=35% drop indicates panic, bank run, or unannounced exploit (`HIGH RISK` / `Exit Urgently`).

### 2. Category Complexity Baseline
- **Lending / Core Staking:** Can reach `LOW RISK` when large, old, immutable/timelocked, and running current code with conservative oracles.
- **DEXs, AMMs, LP Vaults, Yield Aggregators, Perps, CDPs, Bridges:** Start at **`MID RISK` minimum**. Constant-product/concentrated-liquidity math, custom hooks, reward accounting, cross-chain messaging, and impermanent loss require active monitoring.

### 3. Chain and L2 Maturity
- **Ethereum mainnet / mature Stage-1+ L2s:** Standard baseline (still verify protocol-level risks).
- **Stage-0 L2s (L2BEAT):** Missing fraud/validity proof maturity, missing or short exit windows, or centralized upgradability. Stage-0 with <$100M TVL (or unknown TVL) is `HIGH RISK`; Stage-0 with >=$100M TVL remains at least `MID RISK`.
- **Random / obscure chains or bridges:** Check L2BEAT (`exitWindow`, `securityCouncil`, `stage`) and bridge verifier setup. A **1-of-1 bridge DVN** or centralized multisig bridge collapses all security onto one key (`HIGH RISK` / `CRITICAL`).

### 4. Forks, Custom Deployment Scripts, and Proxies
- **Upstream math inheritance:** Forks copy latent bugs alongside features (e.g., Balancer V2 -> Berachain BEX). Any fork starts at `MID RISK` minimum.
- **Custom deployment scripts / modified math / proxy changes (`HIGH RISK`):**
  - Non-atomic proxy deployment + `initialize()` calls can be front-run via Multicall3 (CPIMP pattern, as in USPD).
  - ERC-1967 proxy/admin mismatches can hide malicious or hijacked implementations behind explorer UI caches (as in Kinto).
  - Custom Uniswap V4 hooks, bespoke share vaults (empty ERC-4626 inflation), or modified rounding logic carry elevated exploit probability.

### 5. Admin Controls, Upgrade Authority, and Signer Hygiene
- **EVM:** Inspect proxy implementation, `ProxyAdmin`, owner type (EOA vs. multisig), and timelock delay. Mutable admin/upgrade keys with zero timelock = `HIGH RISK`.
- **Solana:** Run `solana program show <PROGRAM_ID>`. `Authority: none` confirms an immutable program; a live upgrade authority means the keyholder can push arbitrary program changes (`MID RISK` caution if governed by a known multisig/timelock, `HIGH RISK` if single-key or opaque).
- **Token / Mint Controls (Solana):** Check RugCheck for active `freezeAuthority`, `mintAuthority`, or Token-2022 `permanentDelegate` (immediate `CRITICAL / DO NOT USE` if malicious/unconstrained).
- **Operational signing risk:** Even multisigs fail if signers blind-sign compromised frontends (Bybit/Safe) or sign offline Solana Durable Nonces / EIP-7702 delegations (Drift, Binance).

### 6. Audits, Bounties, and Oracle Design
- **Audits:** Zero public audits = `HIGH RISK`. Presence of Tier-1 audits (Trail of Bits, Zellic, OtterSec, Spearbit/Cantina, OpenZeppelin, Certora, Solodit records) reduces baseline risk only when matching the **exact deployed commit** and when "Low" severity findings on pricing/state sync were not brushed off (cf. Hylo Protocol Dec 2026).
- **Bug Bounties:** Check Immunefi active bounties and maximum payout relative to TVL.
- **Oracles:** Spot AMM prices, unguarded share-price ratios, or dual live-vs-epoch exchange rates are flash-loanable (`HIGH RISK`).

## Verified Free Read-Only Data Sources

- **DeFiLlama:**
  - Protocol details & TVL history: `https://api.llama.fi/protocol/{slug}`
  - All protocols summary: `https://api.llama.fi/protocols`
  - Stablecoin pegs & supply: `https://stablecoins.llama.fi/stablecoins?includePrices=true`
  - Hacks database: `https://defillama.com/hacks`
  - Dead/rugged adapters list: `deadAdapters.json` in `DefiLlama/DefiLlama-Adapters`
- **L2BEAT:** `https://l2beat.com/api/scaling/summary` (Stage 0 / 1 / 2, exit window, security council)
- **Immunefi:** `https://immunefi.com/public-api/bounties.json` (active bug bounty max payout)
- **RugCheck (Solana):** `https://api.rugcheck.xyz/v1/tokens/{mint_address}/report`
- **Solana CLI:** `solana program show <PROGRAM_ID>` (`Authority: none` vs. mutable upgrade authority)
- **Audits, Ratings & Post-Mortems:** Solodit (`solodit.cyfrin.io`), Trail of Bits, Zellic, OtterSec, Spearbit/Cantina, OpenZeppelin, Certora, DeFiSafety, Bluechip (stablecoins), Rekt.news.
