# Changelog

All notable changes to this project will be documented in this file.

This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html) and uses
the [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format.

---

## [1.5.5] - Unreleased

### Changed

- Updated dictionary data

### Fixed

- Fixed EPUB creation on Windows RAM disks where canonical path
  resolution fails with WinError 1, while preserving filesystem
  containment checks and transactional output guarantees.

---

## [1.5.4] - 2026-12-12

### Changed

- Update dictionary data.
- Updated Unicode Compatibility mapping table.
- CLI: optimized cjk encoding auto-detect.
- Use an exact two-code-point prefix filter to skip impossible phrase probes in
  S2T-family first rounds. See the [experiment report](dev-docs/second-scalar-gate-experiment.md)
  for timing, memory, and multiprocessing results.
- Stream Office and EPUB entries and preserve processing errors during ZIP cleanup.
- Validate temporary EPUB archives before replacement and reject source aliases.
- Use per-document font markers and reject missing, repeated or reordered markers.

---

## [1.5.3] - 2026-12-04

### Added

- CLI: added auto-detect cjk text encoding for subcommand convert input file.

### Changed

- Updated and refined dictionary data.

---

## [1.5.2] - 2026-11-14

### Fixed

- Use serial conversion in Pyodide/Emscripten and WASI, on single-core systems,
  when CPU counts are unavailable, or when multiprocessing cannot be imported.
- Import multiprocessing lazily for eligible large conversions. Preserve native
  multicore thresholds, matching semantics, and propagation of worker failures.

### Tests

- Add serial/parallel parity and multiprocessing portability regression coverage.

---

## [1.5.1] - 2026-11-13

### Changed

- Update dictionary data.
- Optimized font placeholder restoration during Office and EPUB document conversion.

---

## [1.5.0] - 2026-10-27

### Added

- Add Small Seal Script conversion configs: `s2seal`, `t2seal`, `seal2s`, and `seal2t`, available through
  Python configuration selection and the CLI.
- Add direct conversion APIs: `OpenCC.s2seal()`, `OpenCC.t2seal()`, `OpenCC.seal2s()`, and `OpenCC.seal2t()`,
  each supporting optional punctuation conversion without changing the active configuration.
- Add `DictSlot.SealCharacters`, `DictSlot.SealCharactersRev`, `DictSlot.SealVariants`, and
  `DictSlot.SealVariantsRev`, including text/JSON loading and existing custom dictionary append/override workflows.

### Changed

- Extend cached conversion plans and starter unions for the Seal dictionary rounds, matching the OpenccNet
  conversion order and punctuation handling.
- Include the four Seal dictionaries in the packaged `dictionary_maxlength.json` data. Legacy custom dictionary
  directories and JSON files may omit the new slots.
- Update dictionary data and Unicode Compatibility mapping table.

### Performance

- Optimized font placeholder restoration during Office and EPUB document conversion.
- Replaced repeated whole-document string replacements with a single-pass restoration algorithm, avoiding quadratic
  performance degradation when processing documents containing numerous font declarations.
- Reduced unnecessary string allocations and repeated scans of XML/XHTML content.
- Preserved existing font declarations, placeholder formats, conversion behavior, and public APIs.
- Improved performance for font-heavy documents, particularly large EPUB files with thousands of font declarations.

### Tests

- Added regression coverage for font placeholder restoration, including known and unknown placeholders and non-recursive
  replacement behavior.

---

## [1.4.4] - 2026-10-10

### Added

- CLI:

    - Add compatibility normalization (`-n` / `-E`) to Office and EPUB conversion.
    - Add DeTofu (`--detofu [level]` / `--detofu-file`) to Office and EPUB conversion.
    - Support the full `Normalize -> Convert -> DeTofu` pipeline consistently across text and document conversion.

### Changed

- Update bundled dictionary data and Unicode compatibility mappings.
- Optimize dictionary matching with indexed starter lengths, including single-character keys.
- Refine public API docstrings and usage documentation for configuration handling, conversion error reporting,
  custom dictionary ordering and mutation, and the Office/EPUB text transformation pipeline.
- CLI:

    - Refactor text and Office/document conversion to share a common text transformation pipeline.
    - Validate DeTofu levels through the shared backend parser for both `convert` and `office`.
    - Require `--detofu` when `--detofu-file` is specified.
- Office/document conversion:

    - Decouple Office/EPUB container processing from `OpenCC` by passing a generic `str -> str` text converter to the
      Office helper.
    - Preserve existing document-format, XML, ZIP, XLSX, EPUB, and font-preservation behavior while allowing
      normalization and DeTofu to compose with conversion.

---

## [1.4.3] - 2026-08-29

### Added

- Added Unicode compatibility normalization APIs:
    - `OpenCC.normalize_compat()` for CJK Compatibility Ideographs.
    - `OpenCC.normalize_unicode_compat()` for additional Unicode CJK compatibility forms and allographs.
    - `OpenCC.normalize_compat_extended()` for combined extended and CJK compatibility normalization.
- Added bundled Unicode compatibility mapping data for normalizing legacy, compatibility, radical, and mapped CJK
  allograph forms before `OpenCC` conversion.
- CLI: Added `-n/--norm-compat` and `-E/--norm-compat-extended` to normalize Unicode compatibility forms before text
  conversion; `-E` takes precedence when both options are specified.

### Changed

- Updated dictionary data.
- Refined CLI text input/output handling for interactive consoles, redirected streams, encoding validation, and clearer
  conversion status reporting.
- Added input/output path validation to prevent overwriting the source file during `convert` and `office` conversions.
- Refactored Traditional-region and Japanese punctuation handling to use cached conversion plans with a dedicated
  `StPunctOnly` union instead of post-conversion punctuation translation.
- Custom `STPunctuations` dictionaries now apply consistently to `t2tw`, `t2twp`, `tw2t`, `tw2tp`, `t2hk`, `t2hkp`,
  `hk2t`, `hk2tp`, `t2jp`, and `jp2t` punctuation-enabled conversions.
- Extended DeTofu table with ST candidates and renamed `TSCharactersTofu.txt` to `CharactersTofu.txt`.

---

## [1.4.2] - 2026-08-01

### Added

- Add direct Hong Kong phrase conversion configs and APIs: `t2hkp` / `OpenCC.t2hkp()` and `hk2tp` /
  `OpenCC.hk2tp()`.
- Add `DictSlot.parse()` for normalizing enum-style, compact, and legacy underscore-separated dictionary slot names.
- Add `DictSlot.canonical_name()` for retrieving the public enum-style dictionary slot name.
- Add `OpenCC.available_slots()` for discovering all currently available canonical dictionary slot names.

### Changed

- Refactor custom dictionary token parsing to delegate slot normalization to `DictSlot.parse()`, while retaining
  `parse_custom_dict_spec()` for complete `slot:mode:path` values.
- Update dictionary data.
- Flatten direct `t2twp` and `tw2tp` conversion from two dictionary passes to one by using the Taiwan phrase/variant
  triple unions.
- Rename the internal Taiwan and Hong Kong triple union keys to `TwTriple`, `TwRevTriple`, `HkTriple`, and
  `HkRevTriple`.
- Apply repeated CLI/API custom dictionary specifications sequentially in their supplied order, including multiple files
  and mixed append/override operations for the same slot.
- Expand CLI help and README coverage for supported configs and slots, defaults, encodings, DeTofu, stdin/stdout, and
  dictionary-generation formatting options.

### Fixed

- Make all `DictionaryMaxlength` custom-dictionary APIs use `DictSlot.parse()` consistently, including enum-style
  underscore names such as `ST_PHRASES`.
- Add release-gating tests for the minimum and latest supported Python versions before publishing artifacts.
- Complete the public DeTofu and `OpenccConfig.parse()` docstring contracts.
- Report expected text-conversion and dictionary-generation failures as concise stderr messages with exit code 1 instead
  of exposing Python tracebacks.

---

## [1.4.1] - 2026-07-15

### Added

- Added `OpenCC.from_dict_files(config, specs)` for post-load custom dictionary file loading on top of the packaged JSON
  dictionaries.
- Added CLI `--custom-dict slot:mode:path` support for the `convert`, `office`, and `dictgen` subcommands.
- Added `opencc_purepy.utils.CustomDictSpec` plus helper functions for parsing and grouping custom dictionary
  specifications into `append` and `override` mappings.

### Fixed

- Fixed custom dictionary CLI/API loading so append-only custom dictionary files preserve the packaged dictionaries for
  all remaining conversion rounds, such as `hk2sp` custom Hong Kong phrase mappings followed by the built-in
  Traditional-to-Simplified conversion.
- Fixed `dictgen --custom-dict` so custom dictionary specifications are correctly applied when generating packaged
  dictionary JSON output.

---

## [1.4.0] - 2026-06-24

### Changed

- Update dictionary data to reduce conversion ambiguity.
- Optimized CLI subcommand `office`.
- Refactored Japanese conversion dictionaries to follow the upstream `OpenCC` JP Shinjitai layout.
- Replaced `JPVariants` / `JPVariantsRev` with `JPSCharacters` / `JPSCharactersRev` / `JPSPhrases`.
- `t2jp` now uses `JPShinjitaiCharactersRev.txt`.
- `jp2t` now uses `JPShinjitaiPhrases.txt` + `JPShinjitaiCharacters.txt`.
- Users with custom dictionary folders or generated `opencc_purepy/dicts/dictionary_maxlength.json` snapshots must
  update/regenerate them.

---

## [1.3.3] - 2026-06-14

### Added

- Added DeTofu display-compatibility fallback support for rare non-BMP CJK extension characters.
- Added direct Hong Kong phrase conversion configs:

    - `s2hkp`
    - `hk2sp`
- Added `HKPhrases.txt` / `HKPhrasesRev.txt` dictionary slots:

    - `DictSlot.HKPhrases` / `hk_phrases`
    - `DictSlot.HKPhrasesRev` / `hk_phrases_rev`
- Added union-cache triples:

    - `S2HkpR2HkTriple`
    - `Hk2SpR1HkRevTriple`
- Added `DeTofuLevel` threshold-based extension filtering:

    - `ExtB`
    - `ExtC`
    - `ExtD`
    - `ExtE`
    - `ExtF`
    - `ExtG`
    - `ExtH`
    - `ExtI`
- Added `DeTofuMap` for built-in and custom fallback mappings.
- Added built-in fallback mappings loaded from `TSCharactersTofu.txt`.
- Added support for custom DeTofu fallback files.
- Added support for custom in-memory DeTofu fallback pairs.
- Missing `HKPhrases.txt` / `HKPhrasesRev.txt` files are treated as empty dictionaries when loading from TXT dictionary
  directories for backward compatibility.
- Added `OpenCC` convenience APIs:

    - `OpenCC.detofu(...)`
    - `OpenCC.detofu_with_custom_file(...)`
    - `OpenCC.detofu_with_custom_pairs(...)`
- Added DeTofu unit test coverage.

### Changed

- Added forward TW/HK regional variant phrase dictionary slots:

    - `DictSlot.TWVariantsPhrases` / `tw_variants_phrases` backed by `TWVariantsPhrases.txt`
    - `DictSlot.HKVariantsPhrases` / `hk_variants_phrases` backed by `HKVariantsPhrases.txt`
- Refactored forward TW/HK variant conversion to apply phrase-level regional variant mappings before character-level
  mappings:

    - `tw_variants_phrases` before `tw_variants`
    - `hk_variants_phrases` before `hk_variants`
- Renamed internal union cache keys:

    - `TwVariantsOnly` → `TwVariantsPair`
    - `HkVariantsOnly` → `HkVariantsPair`
- Regenerated bundled `opencc_purepy/dicts/dictionary_maxlength.json` to include the new forward regional variant phrase
  slots.
- Preserved existing reverse TW/HK regional variant behavior.
- Updated and optimized dictionary data to reduce ambiguity.
- Refactored `s2twp` from three conversion rounds to two rounds by combining Taiwan phrase and variant normalization
  into a single round, matching upstream `OpenCC` behavior and improving conversion efficiency.
- Removed obsolete Python 2.x and Python < 3.5 compatibility code paths.
- Simplified typing imports and removed legacy typing fallback shims.
- Removed obsolete punctuation conversion fallback logic for unsupported Python versions.

---

## [1.3.2] - 2026-05-31

### Changed

- Update and optimize dictionary data to reduce ambiguity.
- Optimized `serialize_to_json()`

---

## [1.3.1] - 2026-05-24

### Changed

- Update and optimize dictionary data.

### Fixed

- Fixed invalid dictionary entry in dictionary data.

---

## [1.3.0] - 2026-05-23

### Added

- Added `StarterUnion` / `UnionCache` conversion pipeline for faster warm conversions.
- Added `DictSlot` enum for strongly-typed `OpenCC` dictionary slot selection.
- Added `DictSlotLike` compatibility type for accepting both `DictSlot` and legacy `str` slot keys.
- Added `st_punctuations` and `ts_punctuations` dictionary slots.
- Added `DictSlot.ST_PUNCTUATIONS` and `DictSlot.TS_PUNCTUATIONS` for punctuation dictionary customization.
- Added bundled `STPunctuations.txt` and `TSPunctuations.txt` dictionaries.
- Added post-load custom dictionary APIs:
    - `DictionaryMaxlength.with_custom_dicts()`
    - `DictionaryMaxlength.with_custom_dict_files()`
- Added support for exact in-memory custom dictionary keys, including keys containing spaces.
- Added protection against mutating the shared global `DictionaryMaxlength` provider through post-load custom dictionary
  APIs.
- Added enhanced benchmark scenarios:
    - `cold_total`
    - `post_init_cold`
    - `warm`

### Changed

- Refactored the main `OpenCC` conversion path to use cached starter-union dictionaries while preserving the legacy
  public conversion methods and config validation behavior.
- Refactored `DictionaryMaxlength.from_dicts()` to support typed dictionary slot mappings.
- Improved dictionary slot validation with centralized slot normalization helpers.
- Added support for both enum-name (`"ST_PHRASES"`) and legacy attribute-style (`"st_phrases"`) slot resolution.
- Preserved backward compatibility for existing `str`-based dictionary slot APIs.
- Preserved custom dictionary append and override semantics:
    - append mode remains late-comer-wins for duplicate keys.
    - override mode still replaces the entire target slot before appends are applied.
- Refactored public API typing hints for improved IDE completion and static analysis support.
- Improved `from_dicts()` documentation and examples to include `DictSlot` usage.
- Moved dictionary slot definitions into dedicated `dict_slot.py` module for cleaner public API organization.
- Updated dictionary JSON schema for punctuation slot support.
- Kept older JSON dictionaries without `st_punctuations` or `ts_punctuations` loadable by defaulting missing punctuation
  slots to empty dictionaries.
- Kept legacy custom dictionary directories loadable when punctuation text files are absent.
- Clarified the distinction between OpenCC-compatible text dictionary files and exact in-memory custom dictionary pairs.
- Improved large-text steady-state conversion performance.

### Performance

- Warm conversions reuse cached starter indexes after the first conversion for a given dictionary/config path.
- First conversion may include union-cache initialization cost, so benchmark output now separates total cold startup,
  post-init cold conversion, and warm conversion timings.

### Tests

- Added coverage for:
    - basic `s2t` / `t2s` conversion
    - punctuation conversion through the new punctuation slots
    - append mode
    - override mode
    - post-load custom dictionary APIs
    - exact-key custom dictionary pairs
    - shared-provider mutation protection
    - `DictSlot` punctuation enum usage
    - old JSON compatibility
    - legacy dictionary directories without punctuation files
    - the warm union-cache path

---

## [1.2.4] - 2026-05-15

### Added

- Added custom dictionary loading through OpenCC-compatible dictionary slots, including append mode for user/company
  terms and override mode for full dictionary replacements.
- Added `OpenCC.from_dicts(...)` for creating converters directly from TXT dictionaries with `appends` and
  `overrides`.
- Added direct `DictionaryMaxlength` customization support through `DictionaryMaxlength.from_dicts(...)`, allowing one
  loaded dictionary container to be shared across many `OpenCC` instances.
- Added the `dictgen` CLI subcommand for generating `opencc_purepy/dicts/dictionary_maxlength.json` from TXT dictionary
  files.

### Notes

- Custom dictionaries follow the `OpenCC` lexicon structure and attach to existing slots such as `st_phrases` or
  `ts_phrases`; this release does not introduce a generic `UserDict.txt` slot.
- No breaking public API changes.

---

## [1.2.3] - 2026-05-14

### Changed

- Preserved public config normalization in CLI parsing so values such as `S2t` and `s2TW` are accepted and normalized
  consistently with `OpenCC`.
- Normalized Office CLI `--format` values case-insensitively while still rejecting unsupported formats.
- Refined punctuation translation typing with a public local translate-table alias for stricter type-checker
  compatibility.

---

## [1.2.2] - 2026-05-14

### Changed

- Updated dictionary data.
- Tightened public config validation so unsupported `OpenCC` configs raise `ValueError` instead of silently falling back
  to `s2t`.
- Updated CLI config and Office format parsing to reuse the public supported-config and supported-format lists.
- Applied punctuation conversion consistently across all public conversion methods.
- Refined punctuation translation typing with a public local translate-table alias for stricter type-checker
  compatibility.

### Fixed

- Included the bundled `OpenCC` dictionary license file in packaged data.

### Notes

- This release remains based on the legacy sequential conversion pipeline.
- The next major version (`v1.3.0`) is planned to introduce `StarterUnion` + `UnionCache` optimizations to reduce
  repeated dictionary lookup overhead and improve conversion performance.

---

## [1.2.1] - 2026-05-08

### Added

- Added PyPI publishing workflow.

### Changed

- Update dictionary data.
- Benchmark results from GitHub CI instead of local.

---

## [1.2.0] - 2026-04-08

### Added

- Added `OpenccConfig` enum for canonical config names and typed config handling.

### Changed

- Updated dictionary data.
- Optimized core conversion and config normalization.
- Improved serial conversion strategy by preferring delimiter-based split ranges for punctuated text while keeping
  direct conversion for single-range input and parallel conversion for very large input.

### Notes

- No breaking public API change.

---

## [1.1.0] - 2025-08-13

### Added

- Add Parallel processing for input text >= 1,000,000 characters.

### Changed

- Changed flag --office to subcommand office
- Office helper now use pathlib module to avoid path string type mismatch warnings.
- Added split string ranges parameters: delimiters inclusive/exclusive.
- Optimized text split for conversion.
- Some minor code optimizations.
- Updated STPhrases.txt

---

## [1.0.3] – 2025-07-06

### Changed

- Optimized internal dictionary caching for better performance.
- Improved punctuation replacement logic using `str.translate()` fallback.
- Improved UTF-8 byte-limit handling in zho_check () by using safe character slicing based on actual encoded byte count
- Ensured accurate language detection without cutting multibyte characters mid-way
- Clarified that the module is compatible with Python 2.7+ (core only).
- Optimized conversion code to reduce intermediate allocations.

---

## [1.0.2] – 2025-06-27

### Fixed

- Improved Chinese text detection accuracy for mixed input.

### Changed

- Rebuilt JSON dictionary after lexicon structure optimization.
- General code cleanup and performance tuning.

---

## [1.0.1] – 2025-06-26

### Added

- Support for Office document (`.docx`, `.xlsx`, `.pptx`, `.odt`) and EPUB text conversion.

### Changed

- Rebuilt dictionary with minor lexicon corrections.
- Codebase optimization and structural cleanup.

---

## [1.0.0] – 2025-06-18

### Added

- Initial release of `opencc-purepy` on PyPI.
- Pure Python OpenCC-compatible engine for Chinese text conversion.
- Supported standard `OpenCC` configs:
    - `s2t`, `s2tw`, `s2twp`, `s2hk`, `t2s`, `tw2s`, `tw2sp`, `hk2s`, `jp2t`, `t2jp`
- CLI tool: `python -m opencc_purepy` for simple command-line conversion.
