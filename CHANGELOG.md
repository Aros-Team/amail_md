# Changelog

## [0.3.0](https://github.com/Aros-Team/amail_md/compare/v0.2.2...v0.3.0) (2026-12-08)


### Features

* **api:** re-export Footnote and Footnotes (US-010) ([0899f19](https://github.com/Aros-Team/amail_md/commit/0899f1956fd228ede6c56b14dd668c6071f1e9ca))
* **charts:** render bar charts and sparklines (US-028) ([6491ddd](https://github.com/Aros-Team/amail_md/commit/6491dddbe4d1f0c32c19fa6dcc8721089198fb18))
* **cli:** migrate CLI to typer (US-004) ([632f0d8](https://github.com/Aros-Team/amail_md/commit/632f0d82823b95cc1ec77bf184805d44cc271d47))
* **code:** optional Pygments highlighting with inline styles and warnings (US-010) ([4f81e61](https://github.com/Aros-Team/amail_md/commit/4f81e61460fb0e09a932bcff5686b6b17c32fbe0))
* **columns:** render and lint real column content (US-021) ([1cd12bc](https://github.com/Aros-Team/amail_md/commit/1cd12bcb2e0ffd54be7a85d4c86775997f60134e))
* **components:** render card and callout blocks (US-026) ([09966bc](https://github.com/Aros-Team/amail_md/commit/09966bc0fb9b7abfdd6642dcf216590aef41b0f5))
* **components:** render KPI tiles, steps and ratings (US-027) ([dfffa44](https://github.com/Aros-Team/amail_md/commit/dfffa446442e965927d089cae6307f3523151fcf))
* **comrak:** parse ::: spacer/columns/column directives (US-021) ([c796107](https://github.com/Aros-Team/amail_md/commit/c796107f22b3b98c6194b4141c15fa2ef048482c))
* **config:** add frontmatter theme resolution and resources-origin (US-002) ([4872c0e](https://github.com/Aros-Team/amail_md/commit/4872c0ef0a6522db122cb03a8201b83369ad3ed4))
* **config:** apply frontmatter theme and return meta/warnings (US-002) ([3c67a4a](https://github.com/Aros-Team/amail_md/commit/3c67a4a31d264d5644878b8d3c207e93ec3101fb))
* **diagram:** render mermaid flowcharts as HTML tables (US-019) ([ebb6fb5](https://github.com/Aros-Team/amail_md/commit/ebb6fb51e59ad8757dd9f43ac1c884660174ca43))
* **directives:** parse card and callout containers (US-026) ([51d102f](https://github.com/Aros-Team/amail_md/commit/51d102f912eb49bed9e060f9e3754e90560499ca))
* **directives:** parse chart and sparkline components (US-028) ([93f920d](https://github.com/Aros-Team/amail_md/commit/93f920d75654fc5eb3b2ea2c042592c3b4308d5b))
* **directives:** parse KPI, steps and rating components (US-027) ([15484f8](https://github.com/Aros-Team/amail_md/commit/15484f8c45829c4f18980ee00887ff8fd1385c4e))
* **docs:** align the docs palette with the teal playground (US-020) ([1a32561](https://github.com/Aros-Team/amail_md/commit/1a325611f4b17706577edbc626a9136111ccde1f))
* **formatter:** implement format_markdown and CLI format (US-009) ([0c78a61](https://github.com/Aros-Team/amail_md/commit/0c78a6118eb78573558a5c6a16a3fcd079b2f8b4))
* **gfm:** render task lists and footnotes as email-safe HTML (US-010) ([a865256](https://github.com/Aros-Team/amail_md/commit/a865256cea04adaa8afe6961514fc0e8d500ddcd))
* **inline:** render strong/em/del/code/links as safe inline HTML (US-010) ([3b2ca42](https://github.com/Aros-Team/amail_md/commit/3b2ca426e91baa6163201c4ee3d32d9a02a756e4))
* **linter:** add missing lint codes and catalog (US-003) ([fe49896](https://github.com/Aros-Team/amail_md/commit/fe498966ec5b0a4480cf9141c9760f84209171f1))
* **lint:** lint inline links/images with real source positions (US-010) ([a82df9a](https://github.com/Aros-Team/amail_md/commit/a82df9a74e8d335e4d910878a71ce765b62a80a1))
* **math:** render inline and display math as email-safe HTML (US-019) ([e142216](https://github.com/Aros-Team/amail_md/commit/e142216b43cd229896314de477ebf4b14b3d977c))
* **native:** add comrak PyO3 parser crate (US-012) ([9694e9c](https://github.com/Aros-Team/amail_md/commit/9694e9c3c34823ea72e75c39869983e30bbcc3e2))
* **native:** complete comrak parser migration and CI (US-012) ([a53eff4](https://github.com/Aros-Team/amail_md/commit/a53eff415edf3bbbd1a9e68530255901b80614bb))
* **native:** emit markdown-it-compatible tokens with attrs (US-012) ([e20e39a](https://github.com/Aros-Team/amail_md/commit/e20e39a667bee55e2a6218f9f9c2aa2c739b7275))
* **native:** use comrak wheel by default (US-013) ([6cdf097](https://github.com/Aros-Team/amail_md/commit/6cdf097b223cef5b946587ad19b2edb4f2591065))
* **parser:** emit task-list state and footnote tokens (US-010) ([f807271](https://github.com/Aros-Team/amail_md/commit/f8072718c839894798cdc49ff9540c671e8d7717))
* **parser:** integrate native comrak adapter with fallback (US-012) ([18713b6](https://github.com/Aros-Team/amail_md/commit/18713b6c6d9349fe134d418be23b2ade9d1ff2de))
* **plaintext:** render text/plain from the email structure (US-022) ([63f4d51](https://github.com/Aros-Team/amail_md/commit/63f4d511b68b9abd51f2d458a23de8b62ad0692a))
* **playrun:** add browser render contract and configurable CORS (US-020) ([2ad6913](https://github.com/Aros-Team/amail_md/commit/2ad69130d4fe4d899bb4e7cac8646b3feb7d8884))
* **playrun:** add FastAPI render API (US-007) ([0300e0d](https://github.com/Aros-Team/amail_md/commit/0300e0d78afa47dbc6440f82aa93b9cb05f1da1c))
* **samples:** add six email types with distinct palettes (US-024) ([cffdbf6](https://github.com/Aros-Team/amail_md/commit/cffdbf67ab360582576b42d18f1a132a5de1121e))
* **samples:** add spending chart and open-rate sparkline (US-028) ([8bedc17](https://github.com/Aros-Team/amail_md/commit/8bedc174ad4e7749bce95c53ccfed895cf2215cf))
* **samples:** add the math and diagrams playground sample (US-019) ([50638fc](https://github.com/Aros-Team/amail_md/commit/50638fcdd09195758e4af42cb6bf8457e0b822f1))
* **samples:** add the Northstar Bank brand banner (US-025) ([520b2e4](https://github.com/Aros-Team/amail_md/commit/520b2e400eb06eb1107f9fff744ff6f03a9d497b))
* **samples:** add utility emails with distinct layouts (US-024) ([4caa785](https://github.com/Aros-Team/amail_md/commit/4caa785000c7114f9e6ae90c9cc982bb1a7459ea))
* **samples:** enrich email examples with images and more elements (US-024) ([1647189](https://github.com/Aros-Team/amail_md/commit/16471890da7caad9b41222433a3679ee44748f91))
* **samples:** redesign the bank emails without fake branding (US-025) ([931cd5c](https://github.com/Aros-Team/amail_md/commit/931cd5c65144c077a7b7113f7f18296e47d29ca6))
* **samples:** render the gallery with the theme v2 card (US-025) ([316b8a5](https://github.com/Aros-Team/amail_md/commit/316b8a5055b8900d7436399269c58365856e4843))
* **samples:** self-host images and vary typography (US-024) ([164dc90](https://github.com/Aros-Team/amail_md/commit/164dc902e6a36c379a0bf8964db44ffdc4744a7c))
* **samples:** show KPI tiles, steps and ratings (US-027) ([dbb3665](https://github.com/Aros-Team/amail_md/commit/dbb3665baae5acc4c4735defdbc62d73204f24b8))
* **samples:** showcase real columns and spacer in the playground (US-021) ([da8f06e](https://github.com/Aros-Team/amail_md/commit/da8f06e94623013aac0926f175affaf7956f6682))
* **samples:** use a professional bank email structure (US-025) ([9efe4aa](https://github.com/Aros-Team/amail_md/commit/9efe4aaf7fe7b0a62f85beb9e44d12785c6effcb))
* **samples:** use cards and callouts in the bank emails (US-026) ([3996697](https://github.com/Aros-Team/amail_md/commit/3996697ac5f205a3c6e7467cf80f772dbef3d9c0))
* **tables:** email-safe GFM tables with inline cells and parser parity (US-010) ([05df1f8](https://github.com/Aros-Team/amail_md/commit/05df1f8ba19d4f01c3184bd4b7b986b2053b7716))
* **theme:** add theme v2 tokens and defaults (US-025) ([e8fbfa0](https://github.com/Aros-Team/amail_md/commit/e8fbfa0d73bc7fd2402109fae07dea57207235d5))
* **theme:** render the v2 card, typography and element styles (US-025) ([d7fd675](https://github.com/Aros-Team/amail_md/commit/d7fd675aeed7ecfc590796684814b23f31645f55))
* **web:** add deterministic playground samples and fixture exporter (US-020) ([903df70](https://github.com/Aros-Team/amail_md/commit/903df709676d9889031dd50aedd117a2cd1f0dbd))
* **web:** add playground editor and sandboxed email preview (US-020) ([1cf9382](https://github.com/Aros-Team/amail_md/commit/1cf9382d8953411d50b6eb2e9822385041f40445))
* **web:** add playground shell with teal design tokens (US-020) ([bcd8438](https://github.com/Aros-Team/amail_md/commit/bcd84381310da05ca966d44a6911539249618c45))
* **web:** add the templates gallery and update site navigation ([1de28b2](https://github.com/Aros-Team/amail_md/commit/1de28b236223367a01112d99c0e387e51d73a25d))
* **web:** publish playground and docs as one Pages artifact (US-020) ([048bf9b](https://github.com/Aros-Team/amail_md/commit/048bf9be712786344a487d2c74ecfbef9e8dde8b))
* **web:** render edits live and keep links contained in the preview ([bd07b59](https://github.com/Aros-Team/amail_md/commit/bd07b59489c37e5f710302d02cd97bf6f3aff267))
* **web:** self-host Inter and JetBrains Mono (US-020) ([8d49df4](https://github.com/Aros-Team/amail_md/commit/8d49df4cf77df8625a3df53b27e5c3b815f091da))
* **web:** show a visible examples strip in the playground (US-024) ([2a3ab3b](https://github.com/Aros-Team/amail_md/commit/2a3ab3b05ab539401605589d84cba5e8d23fdac5))


### Bug Fixes

* **inline:** keep text around inline links/images in paragraphs (US-010) ([4ce4b62](https://github.com/Aros-Team/amail_md/commit/4ce4b62ee325824918d35046a079a0e44b321bfa))
* **kpis:** keep KPI values on one line (US-027) ([1837558](https://github.com/Aros-Team/amail_md/commit/1837558cfa038c331094c4b42e67189ddfcabca7))
* **playrun:** build the native parser into the image and add task playrun ([40fb1a5](https://github.com/Aros-Team/amail_md/commit/40fb1a575c12b9aecfc4b50be88ca6f886e7d15f))
* **playrun:** include LICENSE in the image build context ([abc2ce7](https://github.com/Aros-Team/amail_md/commit/abc2ce7b0d516600f8b1ac826cb3ef245390a93c))
* **samples:** keep dark theme contrast and compact invoice heading (US-025) ([6c3b545](https://github.com/Aros-Team/amail_md/commit/6c3b545938d8a81486ea9cf889c409184cb7f676))
* **samples:** render the banking security warning as plain copy (US-024) ([c7cd454](https://github.com/Aros-Team/amail_md/commit/c7cd4545187011e72b281db7be106d8185b9fd8f))
* **theme:** unify type scale, spacing and callout colors (US-026) ([cc5422d](https://github.com/Aros-Team/amail_md/commit/cc5422dc4f0f73dea8592f0c07494fce011a379f))
* **web:** keep Inter on body instead of inheriting the UA serif (US-020) ([bfdbc70](https://github.com/Aros-Team/amail_md/commit/bfdbc708b69b696fdcf29f3fdd3f521c621ee556))


### Performance Improvements

* **parser:** reuse thread-local MarkdownIt parser (US-011) ([0194c48](https://github.com/Aros-Team/amail_md/commit/0194c48d2b6561779eda83d87c14e6fbf4c63955))
* **verify:** reuse parser and report real source positions (US-011) ([8c3be96](https://github.com/Aros-Team/amail_md/commit/8c3be96630db152f3bfc292bd243edff5293e63a))


### Documentation

* **adr:** adopt comrak + PyO3 native parser (US-012) ([f568dc3](https://github.com/Aros-Team/amail_md/commit/f568dc3354d1963234ac3c55487a184e33989705))
* **charts:** define chart and sparkline components (US-028) ([a24af1b](https://github.com/Aros-Team/amail_md/commit/a24af1bf093721ce40876d10ca7030c5b980134b))
* **components:** define the card and callout contract (US-026) ([db417d9](https://github.com/Aros-Team/amail_md/commit/db417d9ca5efaa110788c3b2b2d65337b08a5f2b))
* **data:** define KPI, steps and rating components (US-027) ([157462a](https://github.com/Aros-Team/amail_md/commit/157462ab7ebba9803f061c9acdedfee03c61591f))
* **diagram:** remove the Mermaid contract and keep math (US-023) ([f3cb99e](https://github.com/Aros-Team/amail_md/commit/f3cb99e6b33603bd3404dd2775180e9b832acaee))
* **diagrams:** align formatter topology and drop stale docs/diagrams (US-009) ([c314ede](https://github.com/Aros-Team/amail_md/commit/c314ede647c78d4aa5a77d0a97684fcc5bc19c80))
* **diagrams:** connect linter to segmenter and public API (US-009) ([65ce7b2](https://github.com/Aros-Team/amail_md/commit/65ce7b22c83c0a54043ecf57c0d79919cb54c464))
* **diagrams:** drop redundant parser note from main flow (US-009) ([c113f9f](https://github.com/Aros-Team/amail_md/commit/c113f9f5e7a484b8276edb2a00f6d93ff0aeea2d))
* **diagrams:** generalize parser role and drop build-tooling note (US-009) ([d7238db](https://github.com/Aros-Team/amail_md/commit/d7238dbc11e6761f26ccde9d5108b0d05cadb768))
* **diagrams:** use bundled C4 stdlib and drop deprecation banner (US-009) ([d6c548a](https://github.com/Aros-Team/amail_md/commit/d6c548ad1681aaba3cd57e2dbb3ab46c916db950))
* **directives:** define the container token contract and ADR-014 (US-021) ([c46ddda](https://github.com/Aros-Team/amail_md/commit/c46dddaba5c49e5e1b65a58d5445a5b3a06c4118))
* **formatter:** define format_markdown contract and diagrams (US-009) ([6a9239f](https://github.com/Aros-Team/amail_md/commit/6a9239f62abfa43832522cf0cfa8d4d5a99e0a21))
* **formatter:** document format_markdown and CLI format (US-009) ([0fb8642](https://github.com/Aros-Team/amail_md/commit/0fb8642a28988293641f170ac6f00555479752ae))
* **gfm:** add ADR-012 inline HTML model and GFM contract (US-010) ([cd15244](https://github.com/Aros-Team/amail_md/commit/cd152446e4d453adf6ed8d301ac3c1dc5559a284))
* **gfm:** document inline, task lists, footnotes, tables and highlighting (US-010) ([cf95a0f](https://github.com/Aros-Team/amail_md/commit/cf95a0f5dcb2cdec1f67641a6773fee12e3074cf))
* **math:** define the math and diagram contract with ADR-017 (US-019) ([4e91ff3](https://github.com/Aros-Team/amail_md/commit/4e91ff33a8757040f54277e738c702f9e23505c6))
* **plaintext:** define the rendered text policy and ADR-016 (US-022) ([6559a6e](https://github.com/Aros-Team/amail_md/commit/6559a6e5867095b3eba9963534b694a3859df96f))
* **theme:** define the theme v2 token contract (US-025) ([04d1d55](https://github.com/Aros-Team/amail_md/commit/04d1d5578fab2811bcac73acead81b51e9e7ba73))
* **us-019:** close math and diagrams story with final capture ([73bab08](https://github.com/Aros-Team/amail_md/commit/73bab087509d0a90536327f22709d8f0c07425e3))
* **us-021:** close containers story with final captures ([ac7286c](https://github.com/Aros-Team/amail_md/commit/ac7286c4461f2fa7344400b2d18f6d46d381f4ef))
* **us-022:** close plaintext story with final capture ([3557fed](https://github.com/Aros-Team/amail_md/commit/3557fedee53caffaaee696571258326dfbfe068f))
* **us-023:** close diagram removal and start the gallery story ([d538e29](https://github.com/Aros-Team/amail_md/commit/d538e297283a369d9fb8397144527e1ae56a25cc))
* **us-024:** close the component-driven gallery ([bfed3e6](https://github.com/Aros-Team/amail_md/commit/bfed3e67db11143cfee31da9d819d095f2dea042))
* **us-025:** close theme v2 ([df350e7](https://github.com/Aros-Team/amail_md/commit/df350e7c672b81b36e58e100eb83efc6934ae804))
* **us-026:** close cards/callouts and start data components ([f1ed59e](https://github.com/Aros-Team/amail_md/commit/f1ed59e643e525c6c03a88c0bd3300553bbc6420))
* **us-027:** close data components and start charts ([b4a6683](https://github.com/Aros-Team/amail_md/commit/b4a6683536913aa56d3ac2cc9befba5d5b2ebb3f))
* **us-028:** close charts and resume the final gallery ([7f216ed](https://github.com/Aros-Team/amail_md/commit/7f216ed71f4e4d4331a8c182c845f07e19419030))
* **web:** close US-020 with final playground and docs captures ([e2a6289](https://github.com/Aros-Team/amail_md/commit/e2a6289882a396405a573757538a67962e7e0be8))

## [0.2.2](https://github.com/Aros-Team/amail_md/compare/v0.2.1...v0.2.2) (2026-12-05)


### Bug Fixes

* **segmenter:** classify plain links as Link, keep {.button} as Button (US-001) ([658fe4a](https://github.com/Aros-Team/amail_md/commit/658fe4ad60ea91dd66d9651d552c18ba3b447eaa))
* **segmenter:** extract inline content for supported elements (US-006) ([79fd0e3](https://github.com/Aros-Team/amail_md/commit/79fd0e3d9556a42c6a45762e3408f024b0181eba))


### Documentation

* fix outdated refs and align ADR location ([93e9983](https://github.com/Aros-Team/amail_md/commit/93e998312129da561bd747a12a6984931de78a0b))
* **planning:** refine backlog and frontmatter/config contracts ([1add939](https://github.com/Aros-Team/amail_md/commit/1add939c5a2fbf5b4f2b47b28ddfc54965ffe911))
* use mermaid diagram in README and activate US-006 ([9766db6](https://github.com/Aros-Team/amail_md/commit/9766db693fd1682015efda926a71a3f2f2523557))

## [0.2.1](https://github.com/Aros-Team/amail_md/compare/v0.2.0...v0.2.1) (2026-09-15)


### Documentation

* align documentation with actual code behavior ([aff579f](https://github.com/Aros-Team/amail_md/commit/aff579fd8b44e1964021ac820dc2e67a7c69d7dc))

## [0.2.0](https://github.com/Aros-Team/amail_md/compare/v0.1.2...v0.2.0) (2026-09-15)


### Features

* define project architecture patterns ([6d383de](https://github.com/Aros-Team/amail_md/commit/6d383deb8dce4334345717f2763b4b446e2db148))
* implement all 11 remaining EmailStructure types (Activity 2) ([9b26960](https://github.com/Aros-Team/amail_md/commit/9b2696014bbb9243b974251da4349a2691040fe3))
* **pipeline:** add base pipeline, Initial Button component, and CLI ([f24513f](https://github.com/Aros-Team/amail_md/commit/f24513f7d836240251de39e2cf224801d087a5a9))


### Bug Fixes

* ignore mrml missing stubs in mypy config ([6b13145](https://github.com/Aros-Team/amail_md/commit/6b131451e08c619d87a5e7956c338a5c62ae86db))


### Documentation

* update architecture diagrams and documentation ([f19f287](https://github.com/Aros-Team/amail_md/commit/f19f2877b6283091276a78f3cc144cf16f4592b5))

## [0.1.2](https://github.com/Aros-Team/amail_md/compare/v0.1.1...v0.1.2) (2026-09-14)


### Documentation

* add GitHub repo icon and fix repository config ([e0b9cb5](https://github.com/Aros-Team/amail_md/commit/e0b9cb529056f956c3a7550fa55f148c5f150e29))
* remove explicit GitHub icon (use default git icon) ([37895d8](https://github.com/Aros-Team/amail_md/commit/37895d8383b68e1de4ba157db03e3f5ede3838d8))

## [0.1.1](https://github.com/Aros-Team/amail_md/compare/v0.1.0...v0.1.1) (2026-09-14)


### Documentation

* add C4 diagrams and architecture decision records ([3e7c0ed](https://github.com/Aros-Team/amail_md/commit/3e7c0ed385fbe1d119d75f90422086b004ecf9be))
* remove redundant Architecture Diagrams nav section ([a62fc53](https://github.com/Aros-Team/amail_md/commit/a62fc536bd97b22b31318b891742b24c9109e028))
* restructure documentation site ([e3d827b](https://github.com/Aros-Team/amail_md/commit/e3d827be42b5b79406c581c1c95722834198a3ed))
* rewrite README for community appeal ([2b744de](https://github.com/Aros-Team/amail_md/commit/2b744dee440098c6a425ad529df1f1113dea580b))
* update ADR-0004 to reflect zensical migration ([94f6891](https://github.com/Aros-Team/amail_md/commit/94f6891e1c6987e16914d9061d80e146c40d3892))
