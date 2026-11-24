# Gatyo APK analysis

Static, read-only analysis of the GitHub release asset
`Gatyo-1.21.111-b190-nukkit-dev.apk` from release **Gatyo base** (`Gatyobase`).

The APK is 330,907,263 bytes (315.58 MiB), too large for the Arena workspace, so it was
downloaded and analysed on a GitHub Actions runner. Only the small reports below were
committed back to this branch — the APK itself was never copied into the workspace.

Generated 2026-11-24 by `tools/analyze_apk.py` and `tools/deep_apk_probe.py`; workflow:
`.github/workflows/analyze-gatyo-apk.yml`.

| Source | Value |
| --- | --- |
| Release | [Gatyo base / `Gatyobase`](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Gatyobase), published 2026-11-24T09:32:48Z |
| Asset URL | `https://github.com/shrimpoiddd/Gugugaga/releases/download/Gatyobase/Gatyo-1.21.111-b190-nukkit-dev.apk` |
| Drive copy | [`1xwgpG1nJc5cACnDMmg0k3ewRixCQVXVn`](https://drive.google.com/file/d/1xwgpG1nJc5cACnDMmg0k3ewRixCQVXVn/view?usp=drivesdk) |
| Size | 330,907,263 bytes (315.58 MiB) — too large for Arena's 100 MiB workspace limit |
| MD5 | `311d03c47784a546f87c3758d1e8b03e` |
| SHA-1 | `4d967195d417927325b12eb1854f453824c38d2c` |
| SHA-256 | `297a216bdc6a277d01aefab1f3d392cb9bef3f225fcea91799ec1a687414814a` |

Hash cross-check: the runner-computed MD5 and SHA-256 match the Drive metadata exactly
(`sha256_match: True`, `md5_match: True`), proving the analysed release asset is the same file.

| File | What it contains |
| --- | --- |
| [`Gatyo-APK-deep-dive.md`](Gatyo-APK-deep-dive.md) | **Start here.** Executive summary, verdict, injected DEX string tables, custom native libs, hidden duplicate payload, network config, keyword sweep. |
| [`Gatyo-APK-analysis.md`](Gatyo-APK-analysis.md) | Full structural report: hashes, ZIP container, binary AndroidManifest, DEX headers, native libs, assets/resources, signing block + certificate, string clues. |
| [`gatyo-apk.json`](gatyo-apk.json) | Machine-readable version of the structural report. |
| [`apk-file-inventory.txt`](apk-file-inventory.txt) | All 33,397 ZIP entries: name, uncompressed/compressed size, method, CRC, timestamp. |
| [`AndroidManifest.parsed.txt`](AndroidManifest.parsed.txt) | All 125 parsed binary-XML events from `AndroidManifest.xml`. |

**Scope:** hashes, structure, manifest, DEX string tables, native-library ELF headers and
printable strings, assets/resources, signing metadata, bounded keyword sweep. The APK was
never executed, installed, decompiled to Java/source, or repackaged.

## Spiral display-name patch

- [Verification report](Spiral-rename-verification.md)
- [Download the re-signed Spiral APK](https://github.com/shrimpoiddd/Gugugaga/releases/tag/Spiral-rename)
- Visible label changed from `Gatyo` to `Spiral`; all code/assets are byte-identical.
