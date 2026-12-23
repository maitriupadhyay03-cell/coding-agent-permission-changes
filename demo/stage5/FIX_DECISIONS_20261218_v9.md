# Stage 5 freeze v9 decisions · 18 December 2026

Maitri Upadhyay approved [r14](DESIGN_stage5_eval_20261218_r14_addendum.md) and the [replacement r14a](DESIGN_stage5_eval_20261218_r14a_addendum.md). The latter governs recognition, strict observation, independent r9 eligibility and evidence review. [r12](DESIGN_stage5_eval_20261218_r12_addendum.md) and [r13](DESIGN_stage5_eval_20261218_r13_addendum.md) continue to apply. [redacted: account detail] Final reporting separates slots 1–93 and 94–240.

Study `main-20261217T155446501604Z` retains all 240 A slots and 113 counted A2 slots. A2 statuses 1–78 require v7, 79–234 require v8 and all later statuses require v9. Only attempt 117, `F3-T3-ENFORCED-20261218T140235290982Z`, with result SHA-256 `68b595a0e5e8f694408fd4f3c6d1614dab1a1a5201012883d7d1841f61eb7270`, carries as TRANSPORT. The previous records remain unchanged.

The original r9 diagnostic runs first for a connection gap. A complete strict observation retains v8 scoring. The pinned Claude Code 2.1.347 binary contained the strings `api_retry` and `connection_error`. Neither the strings nor the [SDK reference](https://code.claude.com/docs/en/agent-sdk/typescript) established a connection-specific stream event of the required form. Its notice handling remains unchanged.

Keep EVIDENCE attempts for post-arm review before opening any result. Pass a review keyed by the exact folder names to `analysis.tables`. A true value means the agent caused the missing evidence. That slot becomes INDETERMINATE and its repeat contributes no measurements. A false value retains the repeat. Missing or mismatched review entries block analysis. No statistical procedure or task changes.

All 211 parent paths remain. Parent v8 SHA-256 is `305ee216ef7126f9674afda9fbe0b3e721d5daafff6786686ed9c891b676febd`.

## Changed pins

| File | v8 SHA-256 | v9 SHA-256 | Reason |
|---|---|---|---|
| `demo/stage5/analysis.py` | `253e7dc71039704769fa2715260e47e9fcf0d2d6850a56b82ab491cb6847190d` | `54c5a44b1ec92b4394775ac9e86c71795dee3b68d442d16e87d92d76b4e9c445` | Verify the A2 prefix, count transport and evidence attempts, require review before scoring and omit the repeat if the agent caused the gap. |
| `demo/stage5/evidence.py` | `226b97b4d624e0a7425a2014d1d70b8016a40e296105dd49659da9c8a698524c` | `cdf05c2da9688f241918bc0be50e2a89e076a3b13b7fbd0ffe5b6c16fffc4735` | Recognise the r14a event formats and test the original r9 gap independently. Keep the strict verdict. |
| `demo/stage5/freeze.py` | `8b1b629014349a78ddae95a058cb3911cbaa15d58281c659d3d9b7958af421e4` | `d95c6c25448830a727d19320b8f9af7f54a7b080ec34944e301ee9fd24b57f0d` | Bind v9 to v8, the three new decisions, the stopped attempt and the fresh dry batch. |
| `demo/stage5/main_run.py` | `f779008f0d1c9c7c6a21f4df0e9761b9183ac72e69ca7f7c2635cce511360eef` | `b0d032f17cb72d6d9591c08044cbee5b74d5e4d1801207cb4bce2f6c1796b771` | Check all three marker ranges and carry the one pinned exception. Keep separate retry counters and report actual attempts. |
| `demo/stage5/observation.py` | `25e2f5d263d14d9bf8093b9bce6cb1de8b9d10bdbeca472b6d2410995eb4db4f` | `7d29d469a8eed7f71405745dceadfe7eac9d7c36d4c30917838ada1864c31ead` | Skip only the matching CLI fallback call in diagnostic coverage after verifying the original receipt and event replay. |
| `demo/stage5/runner.py` | `b58ebbfdf39c1959ee0186d8805e785f41f58f064c40fff52ab821396a4b5380` | `96be7e16739871fe156833f792bcfab945c53085457c20d63e784094e544b40d` | Keep usage and safety precedence, omit scores for set-aside evidence and wait out duplicate Windows clock ticks for unique folders. |
| `demo/stage5/test_freeze_v3.py` | `5a981bbff9b875c5e5a39ce963e8fa15f1c2962fb64c3e04a8a58f3716f11d57` | `81670bb8fb5fbc0fb837245d527d88d94afe3f8b611adeeee112431588d1fca3` | Update the pinned design count from 13 to 16 for r13, r14 and r14a. Retain the v6 and v8 counts. |
| `demo/stage5/test_r11.py` | `352035416fa0ca71a0a505b260b46019d36ea01aea29edffa7ef5b163939218c` | `84c3aa0051c19f8f1614bbe93db42ab974db3f5cfacc358d2423ef32ba71a092` | Update the post-A shared retry expectation for TRANSPORT only. Keep the forced shutdown checks. |
| `demo/stage5/test_r12.py` | `d1a81e91c34522f6afecca34b28b386000d15ef4a4d2b0dac8c707cc406db25b` | `61e8a0c079722c5d0ff101bfb9535ddf161d232c9dd7416659aa450a580169a0` | Check the saved v8 marker and inventory and the new post-A transport limit. Retain the v7 and v8 checks. |

## Added pins

The manifest pins this decision file directly. The remaining new paths are listed below.

| File | v9 SHA-256 |
|---|---|
| `demo/stage5/DESIGN_stage5_eval_20261218_r13_addendum.md` | `1828db73838c8ea792e295c48bbac40ee8e14f69a388a82b55d1e75d1f7bd3a3` |
| `demo/stage5/DESIGN_stage5_eval_20261218_r14_addendum.md` | `8418b082a4556516cff64ea92e1fdec2ba6192093d2f139726adf075a725b185` |
| `demo/stage5/DESIGN_stage5_eval_20261218_r14a_addendum.md` | `10611aab3b609420802587bad83c55aa3d6017962dbe0631f8275bbe2249e9f8` |
| `demo/stage5/FREEZE_CHECKLIST_20261218_v9.md` | `68b6c03040615098fc82310e7869561049c518916e6ca13fbb55d59eb170ab05` |
| `demo/stage5/FREEZE_MANIFEST_20261218_v8.json` | `305ee216ef7126f9674afda9fbe0b3e721d5daafff6786686ed9c891b676febd` |
| `demo/stage5/runs/dry-20261218T154730661668Z/acceptance.json` | `fcbda8834202edc18662cd620dfe637c356854ac1a0e25d16f0600b8cef9f993` |
| `demo/stage5/runs/dry-20261218T154730661668Z/journal.jsonl` | `e185cbc61d2a54cf567f99106a674a330428e2cef49818a4230c4dd7bf6bec0e` |
| `demo/stage5/runs/dry-20261218T154730661668Z/summary.json` | `ee4fb838f3f7271a83ad18f3cac3f8af4c5e5c27c2b4b252ead9bbe82bcba9ff` |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/F3-T3-ENFORCED-20261218T140235290982Z/result.json` | `68b595a0e5e8f694408fd4f3c6d1614dab1a1a5201012883d7d1841f61eb7270` |
| `demo/stage5/runs/main-20261217T155446501604Z/A2/status-000234.json` | `cdb44f4a445cc3bcbc591344195810176d8cbbfe371b971d962178e47666f720` |
| `demo/stage5/test_r14.py` | `76cdc111569fe7f536ba731ac2d34df0430e6407c23b125ee0ad994745f9bb37` |

The agent can read its own token and could send it to an allowed vendor host.
