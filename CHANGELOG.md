# CHANGELOG

<!-- version list -->

## v1.19.3-beta.1 (2026-12-27)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.18.1-beta.1
  ([`5e5ed9e`](https://github.com/EHylands/ha-qolsys-panel/commit/5e5ed9ec16c8d2051c2adddf5167da823fbd8a62))


## v1.19.2 (2026-12-24)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.18.0
  ([`521b46b`](https://github.com/EHylands/ha-qolsys-panel/commit/521b46b3e7f4bc2f618744c972002f062664ee8c))

- Use StatusService, protocol_status was removed in qolsys-controller 1.18
  ([#210](https://github.com/EHylands/ha-qolsys-panel/pull/210),
  [`eb71acf`](https://github.com/EHylands/ha-qolsys-panel/commit/eb71acfec5fe3ff2e681cc5301d1cfd118fd1af6))


## v1.19.1 (2026-12-24)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.17.0
  ([`0936006`](https://github.com/EHylands/ha-qolsys-panel/commit/093600602b3e11af523c82ad4669076c6b5dfca0))


## v1.19.0 (2026-12-21)

### ✨ Features

- **i18n**: Add Turkish translation ([#209](https://github.com/EHylands/ha-qolsys-panel/pull/209),
  [`8741304`](https://github.com/EHylands/ha-qolsys-panel/commit/874130418885ada4ab8a274c94d4d773cd62364d))


## v1.18.0 (2026-12-21)

### 🤖 Continuous Integration

- Cap habluetooth<10 and fix lock activity unique_id test
  ([`9dad034`](https://github.com/EHylands/ha-qolsys-panel/commit/9dad03490fbff615700e41ebfc339a02c0acec2d))

### ✨ Features

- Lock activity event for Z-Wave locks
  ([#208](https://github.com/EHylands/ha-qolsys-panel/pull/208),
  [`89f4a8a`](https://github.com/EHylands/ha-qolsys-panel/commit/89f4a8a157656a46419d621c426484ab2046ed12))


## v1.17.0 (2026-12-20)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.15.0
  ([`1a7eca1`](https://github.com/EHylands/ha-qolsys-panel/commit/1a7eca18584e1a09a7c1673fa2dbb9e593b63515))

- Surface automation device command errors in Home Assistant
  ([#205](https://github.com/EHylands/ha-qolsys-panel/pull/205),
  [`368ce67`](https://github.com/EHylands/ha-qolsys-panel/commit/368ce67eb2ef968454618d07ed603a50b37360ea))

### ✨ Features

- Add entity icons for partition switches, peek-in image and sensors
  ([#206](https://github.com/EHylands/ha-qolsys-panel/pull/206),
  [`bc762ee`](https://github.com/EHylands/ha-qolsys-panel/commit/bc762eedaf486285c1025b5d14ff2d26d856ebc5))

- Let users choose the local IP used for pairing and connecting
  ([#207](https://github.com/EHylands/ha-qolsys-panel/pull/207),
  [`050a68e`](https://github.com/EHylands/ha-qolsys-panel/commit/050a68e07b9f78a02f9a18fd81374565d4397a75))

- Z-Wave notification service binary sensor
  ([#204](https://github.com/EHylands/ha-qolsys-panel/pull/204),
  [`8bd454a`](https://github.com/EHylands/ha-qolsys-panel/commit/8bd454afd4c4db20a61e6798393fabf280454f20))


## v1.16.0 (2026-12-17)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.14.0
  ([`2198cd2`](https://github.com/EHylands/ha-qolsys-panel/commit/2198cd28eef66637e3d76e283142bf8d677c1b4c))


## v1.15.2 (2026-12-13)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.13.4
  ([`4c966d2`](https://github.com/EHylands/ha-qolsys-panel/commit/4c966d27887f514b491663072f1f66b2055da1de))


## v1.15.1 (2026-11-29)

### 🐛 Bug Fixes

- Stop dict-style DeviceInfo access deprecated in HA 2026.12
  ([#197](https://github.com/EHylands/ha-qolsys-panel/pull/197),
  [`b8681e2`](https://github.com/EHylands/ha-qolsys-panel/commit/b8681e26e9ab1cbc69d7d8cc175b9970dec36f9c))


## v1.15.0 (2026-11-24)

### 🐛 Bug Fixes

- Translate alarm panel and setup errors
  ([#193](https://github.com/EHylands/ha-qolsys-panel/pull/193),
  [`89ed4dd`](https://github.com/EHylands/ha-qolsys-panel/commit/89ed4ddffba30b8156ac5ccd605aca1d17c639f4))

- Use has_entity_name for scene and weather entities
  ([#192](https://github.com/EHylands/ha-qolsys-panel/pull/192),
  [`820cf52`](https://github.com/EHylands/ha-qolsys-panel/commit/820cf5296df424e2a31c281ae04e8d9c178846bb))

### 🧹 Chores

- Correct quality scale rule statuses ([#191](https://github.com/EHylands/ha-qolsys-panel/pull/191),
  [`b687704`](https://github.com/EHylands/ha-qolsys-panel/commit/b687704cff3f7877fa99facc62fb178e98fb20ab))

- Ship brand images with the integration
  ([#189](https://github.com/EHylands/ha-qolsys-panel/pull/189),
  [`f4332f1`](https://github.com/EHylands/ha-qolsys-panel/commit/f4332f1a39fc02180ef92a88c86e07877ebce86c))

### 🤖 Continuous Integration

- Disable squash commit body parsing ([#187](https://github.com/EHylands/ha-qolsys-panel/pull/187),
  [`34f0575`](https://github.com/EHylands/ha-qolsys-panel/commit/34f05750bb4fd929ded697eb0d5471418870c0a2))

- Rebuild dev only at the start of a beta build
  ([#188](https://github.com/EHylands/ha-qolsys-panel/pull/188),
  [`2a3f388`](https://github.com/EHylands/ha-qolsys-panel/commit/2a3f388b910a0ceba017801328964844ba0041d4))

### 📝 Documentation

- Add automation examples ([#194](https://github.com/EHylands/ha-qolsys-panel/pull/194),
  [`262de48`](https://github.com/EHylands/ha-qolsys-panel/commit/262de483a75e493f58116cba66a19e3a9efcd77d))

### ✨ Features

- Reload integration on panel device changes
  ([#195](https://github.com/EHylands/ha-qolsys-panel/pull/195),
  [`79e6172`](https://github.com/EHylands/ha-qolsys-panel/commit/79e61727e2513b23bbd5626fbdc7f8c6dbc1c57f))

### ✅ Testing

- Cover remaining config flow error paths
  ([#190](https://github.com/EHylands/ha-qolsys-panel/pull/190),
  [`7ddb3c7`](https://github.com/EHylands/ha-qolsys-panel/commit/7ddb3c748e12d0d2b2b73b62b69e50729e7ad3ab))


## v1.14.4 (2026-11-17)

### 🐛 Bug Fixes

- Add is_available_tamper ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

- Bump qolsys-controller to 1.13.3
  ([`26e9b4a`](https://github.com/EHylands/ha-qolsys-panel/commit/26e9b4a515c0423b2550a03f04c7a70e943594cd))

- Delegate zone availability to qolsys-controller
  ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

- Qolsys-controller test version ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

- Report zones unavailable instead of misleading open/closed states
  ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

- Report zones unavailable instead of misleading openclosed states (#183)
  ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

- Zone tamper ([#184](https://github.com/EHylands/ha-qolsys-panel/pull/184),
  [`cb11be0`](https://github.com/EHylands/ha-qolsys-panel/commit/cb11be0fea06ce6ba8a000579476f6f69c17c282))

### 🤖 Continuous Integration

- Rebuild dev at the start of every beta build
  ([#186](https://github.com/EHylands/ha-qolsys-panel/pull/186),
  [`da9e32c`](https://github.com/EHylands/ha-qolsys-panel/commit/da9e32cceb00ea3cfcc506d0ea59f1089e503efe))


## v1.14.3 (2026-11-16)

### 🐛 Bug Fixes

- Remove device prefixes from panel scene names
  ([#185](https://github.com/EHylands/ha-qolsys-panel/pull/185),
  [`3a83adf`](https://github.com/EHylands/ha-qolsys-panel/commit/3a83adfe376d1f25f38947133227ec4a5446e9ce))


## v1.14.2 (2026-11-10)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.13.2
  ([`b4a7d47`](https://github.com/EHylands/ha-qolsys-panel/commit/b4a7d47d1f62d1061eb3ec08441625b6cf2a8721))

- Set reports_position on valve entity
  ([#181](https://github.com/EHylands/ha-qolsys-panel/pull/181),
  [`0c8fb9d`](https://github.com/EHylands/ha-qolsys-panel/commit/0c8fb9d7ae1b121f64fd7c04ef01eb4a189b70a9))

### 🧹 Chores

- Append controller changelog on any pin change
  ([`7d8547c`](https://github.com/EHylands/ha-qolsys-panel/commit/7d8547c66a3a7ca8215ba9c36d3503d9e49beda3))


## v1.14.1 (2026-11-09)

### 🐛 Bug Fixes

- Use a select for MQTT QoS option ([#179](https://github.com/EHylands/ha-qolsys-panel/pull/179),
  [`28f247a`](https://github.com/EHylands/ha-qolsys-panel/commit/28f247ace1af7f470e06e725f93a9f5e6195ff06))


## v1.14.0 (2026-11-09)

### ✨ Features

- Add advanced MQTT settings to options flow
  ([#178](https://github.com/EHylands/ha-qolsys-panel/pull/178),
  [`c5c3d9b`](https://github.com/EHylands/ha-qolsys-panel/commit/c5c3d9ba045563f5a99448f8ab47f6a170bfce83))


## v1.13.3 (2026-11-08)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.13.0
  ([`f08e3ea`](https://github.com/EHylands/ha-qolsys-panel/commit/f08e3eadd20f65357d0566e8672b5c98b4624c01))


## v1.13.2 (2026-11-07)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.12.8
  ([`9a194c9`](https://github.com/EHylands/ha-qolsys-panel/commit/9a194c9707719f422cfa8a7467de97d01ce62669))


## v1.13.1 (2026-11-05)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.12.7
  ([`210f79f`](https://github.com/EHylands/ha-qolsys-panel/commit/210f79f1aacf9f2b84d1fceb0b46667e2c62fc88))

- Stop supervisory zones showing as device_class problem
  ([#177](https://github.com/EHylands/ha-qolsys-panel/pull/177),
  [`a99052b`](https://github.com/EHylands/ha-qolsys-panel/commit/a99052b0c31d81a969cf7b5e8733401b8b7b90d8))


## v1.13.0 (2026-11-04)

### 📝 Documentation

- Add integration options section and users.conf setup for arm/disarm codes
  ([`9be8c2f`](https://github.com/EHylands/ha-qolsys-panel/commit/9be8c2f03236d8d3df13de543126add16fafae27))

### ✨ Features

- Remove devices no longer present on the panel (#70)
  ([#175](https://github.com/EHylands/ha-qolsys-panel/pull/175),
  [`dc5130c`](https://github.com/EHylands/ha-qolsys-panel/commit/dc5130c274557b35a9c5f35179235072c67573ad))


## v1.12.2 (2026-10-29)

### 🐛 Bug Fixes

- Add zone is_on and is_trouble properties based on zone status
  ([#170](https://github.com/EHylands/ha-qolsys-panel/pull/170),
  [`687ab08`](https://github.com/EHylands/ha-qolsys-panel/commit/687ab0843e81b0da45febb57977ea14ee15b9838))

- Attributes depreciation warining for climate entity
  ([#173](https://github.com/EHylands/ha-qolsys-panel/pull/173),
  [`c32dbe4`](https://github.com/EHylands/ha-qolsys-panel/commit/c32dbe4a399c9920a6b65dce1aff6d320f8bb982))

- Bump qolsys-controller to 1.12.6
  ([`75bc14b`](https://github.com/EHylands/ha-qolsys-panel/commit/75bc14b6122a8689949bed80d59c496a36f7d8a3))


## v1.12.1 (2026-10-24)

### 🐛 Bug Fixes

- Report RING event type for IP camera doorbell
  ([#166](https://github.com/EHylands/ha-qolsys-panel/pull/166),
  [`ab933de`](https://github.com/EHylands/ha-qolsys-panel/commit/ab933de13a00d19ee268e1ecb8384dce0c731295))


## v1.12.0 (2026-10-24)

### 🧹 Chores

- Add Home Assistant categories to manifest
  ([`dace5c0`](https://github.com/EHylands/ha-qolsys-panel/commit/dace5c036b9693b0be8ef610eb67adb0a04ba2ae))

- Remove manifest.json categories for now
  ([`73588b2`](https://github.com/EHylands/ha-qolsys-panel/commit/73588b23dc1eaeb64540a819862c7af22ee45d75))

### 🤖 Continuous Integration

- Inline bundled controller changelog, drop license line from release notes
  ([`b52b464`](https://github.com/EHylands/ha-qolsys-panel/commit/b52b464056eda4980617816ad8cb278929d116fd))

### ✨ Features

- Add event entities for IP camera motion and doorbell events
  ([#164](https://github.com/EHylands/ha-qolsys-panel/pull/164),
  [`3f8d8da`](https://github.com/EHylands/ha-qolsys-panel/commit/3f8d8da900e0a807b579a01558c1cd254fb60341))


## v1.11.1 (2026-10-22)

### 🐛 Bug Fixes

- Bump qolsys-controller to 1.12.5
  ([`9a9f984`](https://github.com/EHylands/ha-qolsys-panel/commit/9a9f9843e94214cb1caa904a014016ca50aadecb))

### 🤖 Continuous Integration

- Adopt qolsys-controller workflow process
  ([`3804535`](https://github.com/EHylands/ha-qolsys-panel/commit/3804535fd9ce404ca0142a8f99c17f3ae1d4fd1f))

- Commit qolsys-controller bump as a fix: to trigger releases
  ([`7b6d64a`](https://github.com/EHylands/ha-qolsys-panel/commit/7b6d64aae4eb2f4c124fca91d093fe9ecfed1036))

- Reset dev to main after a stable release
  ([`b94b700`](https://github.com/EHylands/ha-qolsys-panel/commit/b94b700f98e49686023e251930e56eead0653928))

- Surface qolsys-controller bump on the run summary
  ([`f3031c3`](https://github.com/EHylands/ha-qolsys-panel/commit/f3031c3bcd6064ec5657f99ff393ed0485226b4d))


## v1.11.0 (2026-10-20)

### 🐛 Bug Fixes

- 140 feature request bypass open zones
  ([#161](https://github.com/EHylands/ha-qolsys-panel/pull/161),
  [`907e248`](https://github.com/EHylands/ha-qolsys-panel/commit/907e24800fbdb13ac7ff15d2be0dd3554ae4627a))

- IQ2+ panel z-wave lock service improvement
  ([`69fd0ab`](https://github.com/EHylands/ha-qolsys-panel/commit/69fd0abead311a6b25f823d83166e9c748a723dd))

- IQ2+ panel z-wave thermostat service improvement
  ([#158](https://github.com/EHylands/ha-qolsys-panel/pull/158),
  [`0b6f2f4`](https://github.com/EHylands/ha-qolsys-panel/commit/0b6f2f4fdfecb6210ad1a432811715161d05cecc))

### 🧹 Chores

- Align manifest.json version to stable baseline 1.9.0
  ([#144](https://github.com/EHylands/ha-qolsys-panel/pull/144),
  [`319b620`](https://github.com/EHylands/ha-qolsys-panel/commit/319b6200e3dce74fa3465f523a43eebdd875cd3f))

- Update test
  ([`34ed2a7`](https://github.com/EHylands/ha-qolsys-panel/commit/34ed2a7efd38a3d1c42f732286703c00532505fb))

### 🤖 Continuous Integration

- Add label-driven PR workflows, drop sync-dev back-merge
  ([#151](https://github.com/EHylands/ha-qolsys-panel/pull/151),
  [`6116563`](https://github.com/EHylands/ha-qolsys-panel/commit/6116563fa1e09239e163a52da2377a42e936d26e))

- Auto-close dev -> main pull requests
  ([#150](https://github.com/EHylands/ha-qolsys-panel/pull/150),
  [`2000b34`](https://github.com/EHylands/ha-qolsys-panel/commit/2000b34aacf6df71771fde4afa0c541ec3e971ef))

- Manual stable/beta release workflow + CI on all branches
  ([#143](https://github.com/EHylands/ha-qolsys-panel/pull/143),
  [`58eb77b`](https://github.com/EHylands/ha-qolsys-panel/commit/58eb77b0885452cf6ae0170bb27aaaf45b58b1d7))

### ✨ Features

- Add force arm switch ([#157](https://github.com/EHylands/ha-qolsys-panel/pull/157),
  [`a6afab0`](https://github.com/EHylands/ha-qolsys-panel/commit/a6afab0c861c5ff4566e233ba57b3250497e1d39))


## v1.9.1-beta.5 (2026-10-18)

### 🐛 Bug Fixes

- Require qolsys-controller 1.12.3b2 for force arm; CI reads version from manifest
  ([#153](https://github.com/EHylands/ha-qolsys-panel/pull/153),
  [`c7389c7`](https://github.com/EHylands/ha-qolsys-panel/commit/c7389c77b90dd433ffd02cc1b8961587fb62dc67))


## v1.9.1-beta.4 (2026-10-17)

### 🐛 Bug Fixes

- 141 z wave thermostat iq panel 2 ([#146](https://github.com/EHylands/ha-qolsys-panel/pull/146),
  [`458ae9c`](https://github.com/EHylands/ha-qolsys-panel/commit/458ae9cac9e7a95a8e3f277683b9c22173be9719))

- 141 z wave thermostat iq panel 2 hvac mode ignored in set temperature setpoints truncated stale
  state flicker no turn on
  ([`ceb1969`](https://github.com/EHylands/ha-qolsys-panel/commit/ceb1969845620a374170bdb2f270c60cc889fc10))

- 141 z wave thermostat iq panel 2 hvac mode ignored in set temperature setpoints truncated stale
  state flicker no turn on ([#148](https://github.com/EHylands/ha-qolsys-panel/pull/148),
  [`12edc2c`](https://github.com/EHylands/ha-qolsys-panel/commit/12edc2c3ba16c476f3e3246c8308ffa7616a239f))

- 142-z-wave-door-lock-enhancement-iq-panel
  ([`c6ae3e2`](https://github.com/EHylands/ha-qolsys-panel/commit/c6ae3e242817fa462cfac0eaea33c7a38c2fd35f))

- Respect hvac_mode and untruncated setpoints in async_set_temperature
  ([`ceb1969`](https://github.com/EHylands/ha-qolsys-panel/commit/ceb1969845620a374170bdb2f270c60cc889fc10))

- Respect hvac_mode and untruncated setpoints in async_set_temperature
  ([#148](https://github.com/EHylands/ha-qolsys-panel/pull/148),
  [`12edc2c`](https://github.com/EHylands/ha-qolsys-panel/commit/12edc2c3ba16c476f3e3246c8308ffa7616a239f))

- Update version
  ([`5601ff9`](https://github.com/EHylands/ha-qolsys-panel/commit/5601ff926d89ab2408afbdb1d4f8d77564f7821b))

### 🧹 Chores

- Update qolsys-controller
  ([`ceb1969`](https://github.com/EHylands/ha-qolsys-panel/commit/ceb1969845620a374170bdb2f270c60cc889fc10))

- Update qolsys-controller ([#148](https://github.com/EHylands/ha-qolsys-panel/pull/148),
  [`12edc2c`](https://github.com/EHylands/ha-qolsys-panel/commit/12edc2c3ba16c476f3e3246c8308ffa7616a239f))

- Update qolsys-controller ([#146](https://github.com/EHylands/ha-qolsys-panel/pull/146),
  [`458ae9c`](https://github.com/EHylands/ha-qolsys-panel/commit/458ae9cac9e7a95a8e3f277683b9c22173be9719))

- Update test
  ([`34ed2a7`](https://github.com/EHylands/ha-qolsys-panel/commit/34ed2a7efd38a3d1c42f732286703c00532505fb))

- Updtae qolsys-controller
  ([`ceb1969`](https://github.com/EHylands/ha-qolsys-panel/commit/ceb1969845620a374170bdb2f270c60cc889fc10))

- Updtae qolsys-controller ([#148](https://github.com/EHylands/ha-qolsys-panel/pull/148),
  [`12edc2c`](https://github.com/EHylands/ha-qolsys-panel/commit/12edc2c3ba16c476f3e3246c8308ffa7616a239f))

### 🤖 Continuous Integration

- Manual stable/beta release workflow + CI on all branches
  ([#143](https://github.com/EHylands/ha-qolsys-panel/pull/143),
  [`58eb77b`](https://github.com/EHylands/ha-qolsys-panel/commit/58eb77b0885452cf6ae0170bb27aaaf45b58b1d7))


## v1.9.0 (2026-10-10)

### Features

- Add eek-In picture entity to panel device, refreshable via Peek-In service
  ([`1ebb18e`](https://github.com/EHylands/ha-qolsys-panel/commit/1ebb18e8cb3b816498d49f486393f4f2acb9ff52))


## v1.8.4 (2026-10-07)

### Bug Fixes

- Bump qolsys-controller
  ([`27c7946`](https://github.com/EHylands/ha-qolsys-panel/commit/27c79467326dcee8d334151056c099a855313e91))


## v1.8.3 (2026-09-28)

### Bug Fixes

- Adc thermostat service vdState
  ([`f2e6bee`](https://github.com/EHylands/ha-qolsys-panel/commit/f2e6bee3cb2ed3ddaa651abc980dae219ade7112))


## v1.8.2 (2026-09-27)

### Bug Fixes

- Adc thermostat enum
  ([`6f8bdd8`](https://github.com/EHylands/ha-qolsys-panel/commit/6f8bdd8ae5b69ad63ef9bf316881dcaf6ae12baa))


## v1.8.1 (2026-09-27)

### Bug Fixes

- Bumpt qolsys-controller for ADC thermostat enum
  ([`19ff4dd`](https://github.com/EHylands/ha-qolsys-panel/commit/19ff4dda8b4c840d1bc19cd751e1012dc056537c))


## v1.8.0 (2026-09-26)

### Features

- Introduce adc thermostat related function name for future adc thermostat service
  ([`3779189`](https://github.com/EHylands/ha-qolsys-panel/commit/3779189641bdcae63d7ac46c91b85b99771da424))


## v1.7.1 (2026-09-26)

### Bug Fixes

- Thermostat state issue and list values in HVAC mode bitmask parsing
  ([`0db9dca`](https://github.com/EHylands/ha-qolsys-panel/commit/0db9dca5dee192efc3c5b77abe4437980a7c35f2))


## v1.7.0 (2026-09-26)

### Features

- Add support for Z-Wave Central Scene control and multi-endpoint lights and outlets
  ([`c1f0a50`](https://github.com/EHylands/ha-qolsys-panel/commit/c1f0a509b61371caf5f22c90b590bbaa7418c6b8))


## v1.6.5 (2026-09-10)

### Bug Fixes

- Set DEFAULT_DISARM_CODE_REQUIRED = True
  ([`e15cf82`](https://github.com/EHylands/ha-qolsys-panel/commit/e15cf82a39fd8b25a3514203ae54f76aef5dbca5))


## v1.6.4 (2026-09-10)

### Bug Fixes

- Backport @ipleva commit 265fe75
  ([`b16729d`](https://github.com/EHylands/ha-qolsys-panel/commit/b16729d794164eeca9d1a0d1d5ab255815f3a69f))


## v1.6.3 (2026-09-10)

### Bug Fixes

- Backport @ipleva commit cc5edbf
  ([`5cb4ed7`](https://github.com/EHylands/ha-qolsys-panel/commit/5cb4ed7798045096e47a9ea64e11b3ec6abd13fd))


## v1.6.2 (2026-09-10)

### Bug Fixes

- Backport changes from @ipleva commit 9786917
  ([`dd6b9f0`](https://github.com/EHylands/ha-qolsys-panel/commit/dd6b9f0b57e6426c37822df2dd293bcfbc94600b))

### Chores

- **deps**: Bump gitpython from 3.1.43 to 3.1.61
  ([#119](https://github.com/EHylands/ha-qolsys-panel/pull/119),
  [`a7b4361`](https://github.com/EHylands/ha-qolsys-panel/commit/a7b4361a0ffbca80722382f2569dbb3a78796808))

- **deps**: Bump qolsys-controller from 1.7.0 to 1.7.1
  ([#120](https://github.com/EHylands/ha-qolsys-panel/pull/120),
  [`79ea073`](https://github.com/EHylands/ha-qolsys-panel/commit/79ea073c317561c8b1517c37a655ff63c3f8fc0b))


## v1.6.1 (2026-08-27)

### Bug Fixes

- Disable automatic debug log level
  ([`978c302`](https://github.com/EHylands/ha-qolsys-panel/commit/978c3020b1c472d4224f09207603cd8bc4a32ae8))

### Chores

- **deps**: Bump gitpython in the pip group across 1 directory
  ([#113](https://github.com/EHylands/ha-qolsys-panel/pull/113),
  [`17930cf`](https://github.com/EHylands/ha-qolsys-panel/commit/17930cf586d06babd816eae22f2931cddc972232))


## v1.6.0 (2026-08-25)

### Chores

- Semantic relase update
  ([`353160f`](https://github.com/EHylands/ha-qolsys-panel/commit/353160f5f745c5392b4f7e02cacfad536174afe5))

- **deps**: Bump mypy from 2.3.0 to 2.3.1
  ([#112](https://github.com/EHylands/ha-qolsys-panel/pull/112),
  [`63cf6d1`](https://github.com/EHylands/ha-qolsys-panel/commit/63cf6d108692b74c02d7390dfd0f42a06f090943))

- **deps**: Bump qolsys-controller from 1.6.7 to 1.7.0
  ([#110](https://github.com/EHylands/ha-qolsys-panel/pull/110),
  [`aa53f30`](https://github.com/EHylands/ha-qolsys-panel/commit/aa53f30f1b076700ff2a13cbadd9fd50742ccd92))

### Features

- Show pending status on alarm control panel during entry delay
  ([`232332b`](https://github.com/EHylands/ha-qolsys-panel/commit/232332b009a22648f2704f41af8c6221d19199af))


## v1.5.0 (2026-08-10)

### Features

- Bump qolsys-controller to 1.6.7
  ([`633d89a`](https://github.com/EHylands/ha-qolsys-panel/commit/633d89aa547dadbc636ed79b26611fbb17f1ffbb))

- Bump qolsys-controller to 1.6.7
  ([`bae01b2`](https://github.com/EHylands/ha-qolsys-panel/commit/bae01b2fe2243f64f3e747c1b0957f085314358a))


## v1.4.0 (2026-07-24)

### Features

- Add require disarm code option ([#101](https://github.com/EHylands/ha-qolsys-panel/pull/101),
  [`ba8e2bf`](https://github.com/EHylands/ha-qolsys-panel/commit/ba8e2bf252175f625149f91aca731ce0a43675c6))

- Feature update
  ([`9e8303e`](https://github.com/EHylands/ha-qolsys-panel/commit/9e8303efbc6711f3f1bb1775ab157f6bdcb55d1a))

- Feature update ([#101](https://github.com/EHylands/ha-qolsys-panel/pull/101),
  [`ba8e2bf`](https://github.com/EHylands/ha-qolsys-panel/commit/ba8e2bf252175f625149f91aca731ce0a43675c6))


## v1.3.0 (2026-07-05)

### Features

- Adding partition quick exit service
  ([`0086271`](https://github.com/EHylands/ha-qolsys-panel/commit/0086271f29ed6f22f13a4104d6f7bd1bfef7438b))

- Adding partition quick exit service
  ([`885bc81`](https://github.com/EHylands/ha-qolsys-panel/commit/885bc8137d6468ebd9f8846ce3675a3937a92bc5))


## v1.2.8 (2026-06-24)

### Bug Fixes

- Bump qolsys-controller
  ([`3bf2e05`](https://github.com/EHylands/ha-qolsys-panel/commit/3bf2e05904d63a26397b0163f25601500cea43b7))


## v1.2.7 (2026-06-21)

### Bug Fixes

- Allow controller to parse list fan_mode
  ([`ef4c3cc`](https://github.com/EHylands/ha-qolsys-panel/commit/ef4c3cc8c2ac1cefdc9a32c5cfa150cd2d9a40f9))


## v1.2.6 (2026-06-14)

### Bug Fixes

- Add garageTilt1 zone sensor group
  ([`b2df5cd`](https://github.com/EHylands/ha-qolsys-panel/commit/b2df5cd3a2b78260237ba37a49fe93046c5c7fd3))

### Chores

- Update issue template
  ([`2c75e14`](https://github.com/EHylands/ha-qolsys-panel/commit/2c75e14a003592ff3accfc4cb188d322b0f2d884))


## v1.2.5 (2026-06-08)

### Bug Fixes

- Enable auto-bypass for safety sensor when enabled on pane;
  ([`54f2778`](https://github.com/EHylands/ha-qolsys-panel/commit/54f27784fa3009f2a77a7e31e79575c48f20920c))


## v1.2.4 (2026-06-08)

### Bug Fixes

- Enable auto-bypass for safety zone when enable on main panel
  ([`682565f`](https://github.com/EHylands/ha-qolsys-panel/commit/682565f93a5670d6a4fbd31108f1a6f81113cbf4))


## v1.2.3 (2026-06-08)

### Bug Fixes

- Bump version
  ([`9da9407`](https://github.com/EHylands/ha-qolsys-panel/commit/9da9407bfdddae923308b836a09d4dab2f969b3e))


## v1.2.1 (2026-05-27)

### Bug Fixes

- Bump qolsys-controller 1.3.2
  ([`da28175`](https://github.com/EHylands/ha-qolsys-panel/commit/da28175916c9aa809fee7ec547bac8ab7af84869))


## v1.2.0 (2026-05-25)

### Bug Fixes

- Bump version
  ([`008de9c`](https://github.com/EHylands/ha-qolsys-panel/commit/008de9c0c03b6ace9623323b92cfbe70e71c76eb))

- Removing panel.connected value
  ([`1b4bc01`](https://github.com/EHylands/ha-qolsys-panel/commit/1b4bc01aedba68139903849822d6b97e17f010c6))

### Features

- Bump qolsys-controller 1.3.0
  ([`5945e65`](https://github.com/EHylands/ha-qolsys-panel/commit/5945e6545590a74724983577da01e79265ba5424))


## v1.1.1 (2026-05-19)


## v1.1.0-beta.4 (2026-05-19)


## v1.1.0 (2026-05-18)


## v1.0.3-beta.4 (2026-05-18)

### Bug Fixes

- Prevent reconnect loop on cofiguration error
  ([`eaee256`](https://github.com/EHylands/ha-qolsys-panel/commit/eaee25693b369d60fd8d05d87652a56cde3bf3e0))


## v1.0.3-beta.3 (2026-05-16)

### Bug Fixes

- Partition bypass last error
  ([`f220572`](https://github.com/EHylands/ha-qolsys-panel/commit/f2205723ee43bdcaf1e97a2673927427615a4a3c))


## v1.0.3-beta.2 (2026-05-16)

### Features

- Adding partition last_error sensor
  ([`83771b6`](https://github.com/EHylands/ha-qolsys-panel/commit/83771b60a46362f58f0c74c19178ac8bb454927f))


## v1.0.3-beta.1 (2026-05-16)

### Chores

- Badge position in readme.md
  ([`45136f5`](https://github.com/EHylands/ha-qolsys-panel/commit/45136f501501a305264738261e3e08fb9a336172))

- Change workflow name
  ([`962c8e6`](https://github.com/EHylands/ha-qolsys-panel/commit/962c8e6c3aa254b0c51ea0577049a09b14de3035))

- Update badge
  ([`815be67`](https://github.com/EHylands/ha-qolsys-panel/commit/815be67c6d8a11d104a7f5d71861163a89120721))


## v1.0.3 (2026-05-11)

### Bug Fixes

- Cryptography>=44.0.1,<=47.0.0 requirement for older ha installs
  ([`2a93c46`](https://github.com/EHylands/ha-qolsys-panel/commit/2a93c4638d8595fe9dd65137f17a43322c3b9ec2))


## v1.0.2 (2026-05-11)

### Bug Fixes

-
  ([`33d845c`](https://github.com/EHylands/ha-qolsys-panel/commit/33d845c2ac02ca198905c0024e6829ea9a5d358b))


## v1.0.1 (2026-05-08)

### Bug Fixes

- Bump qolsys-controller 1.0.21 - resolve issue where panel failed to reconnect
  ([`d3e0bc3`](https://github.com/EHylands/ha-qolsys-panel/commit/d3e0bc3ae986f0e4dd0319f5e9e841608160cc2e))


## v1.0.0 (2026-05-07)


## v0.5.0-beta.13 (2026-05-07)

### Bug Fixes

- Bump qolsys-controller 1.0.20
  ([`267c66e`](https://github.com/EHylands/ha-qolsys-panel/commit/267c66ecb85c669e0c0811e7398d09f09f2df9a0))


## v0.5.0-beta.12 (2026-05-07)

### Features

- Bump to qolsys-controller 1.0.19
  ([`65dd4be`](https://github.com/EHylands/ha-qolsys-panel/commit/65dd4be124bff13fedff8018f55fec7f4faab788))


## v0.5.0-beta.11 (2026-05-07)

### Features

- Ci-cd 10
  ([`0c8c17d`](https://github.com/EHylands/ha-qolsys-panel/commit/0c8c17d8e36c82148a85002a295dc336fa776bc3))

- Ci-cd 11
  ([`ae1065f`](https://github.com/EHylands/ha-qolsys-panel/commit/ae1065f46b58649f5220f666d96688a13aa1cbaf))

- Ci-cd 13
  ([`434476f`](https://github.com/EHylands/ha-qolsys-panel/commit/434476f067f52687d2df4159b118fca7f4f8cfdf))

- Ci-cd 2
  ([`54ec40f`](https://github.com/EHylands/ha-qolsys-panel/commit/54ec40f8a3b862d19395606e71d9c7df078f8bc3))

- Ci-cd 3
  ([`2e2ce73`](https://github.com/EHylands/ha-qolsys-panel/commit/2e2ce736d58d9d1b1f1e2693671550f8ce40dc35))

- Ci-cd 4
  ([`2e81e8c`](https://github.com/EHylands/ha-qolsys-panel/commit/2e81e8c3bb7bc03bfc405a0915721370734d1352))

- Ci-cd 5
  ([`8af8e9c`](https://github.com/EHylands/ha-qolsys-panel/commit/8af8e9cc4123131e05eebe96468bcdd664cd6ca2))

- Ci-cd 6
  ([`8bdff46`](https://github.com/EHylands/ha-qolsys-panel/commit/8bdff46ddd16ef06e1c5c45d2b66041d6b8f5726))

- Ci-cd 7
  ([`65571c0`](https://github.com/EHylands/ha-qolsys-panel/commit/65571c0f8bc6fdaf321c39aeb3075bb9df63274c))

- Ci-cd 8
  ([`5655e90`](https://github.com/EHylands/ha-qolsys-panel/commit/5655e90a9887d540dbec2279433a5a58ca2fda44))

- Ci-cd 9
  ([`10196c8`](https://github.com/EHylands/ha-qolsys-panel/commit/10196c8b3f4ba47169f877990293123ac025ecc9))

- Create ci-cd pipeline
  ([`9717526`](https://github.com/EHylands/ha-qolsys-panel/commit/971752645783387900a277629b1971e6a09661f7))

- Ct-cd 12
  ([`0d828b1`](https://github.com/EHylands/ha-qolsys-panel/commit/0d828b1e34e001b5ef357b64925ba501f112a56b))


## v1.0.0-beta.1 (2026-05-06)

### Features

- Ci-cd 10
  ([`0c8c17d`](https://github.com/EHylands/ha-qolsys-panel/commit/0c8c17d8e36c82148a85002a295dc336fa776bc3))

- Ci-cd 11
  ([`ae1065f`](https://github.com/EHylands/ha-qolsys-panel/commit/ae1065f46b58649f5220f666d96688a13aa1cbaf))

- Ci-cd 2
  ([`54ec40f`](https://github.com/EHylands/ha-qolsys-panel/commit/54ec40f8a3b862d19395606e71d9c7df078f8bc3))

- Ci-cd 3
  ([`2e2ce73`](https://github.com/EHylands/ha-qolsys-panel/commit/2e2ce736d58d9d1b1f1e2693671550f8ce40dc35))

- Ci-cd 4
  ([`2e81e8c`](https://github.com/EHylands/ha-qolsys-panel/commit/2e81e8c3bb7bc03bfc405a0915721370734d1352))

- Ci-cd 5
  ([`8af8e9c`](https://github.com/EHylands/ha-qolsys-panel/commit/8af8e9cc4123131e05eebe96468bcdd664cd6ca2))

- Ci-cd 6
  ([`8bdff46`](https://github.com/EHylands/ha-qolsys-panel/commit/8bdff46ddd16ef06e1c5c45d2b66041d6b8f5726))

- Ci-cd 7
  ([`65571c0`](https://github.com/EHylands/ha-qolsys-panel/commit/65571c0f8bc6fdaf321c39aeb3075bb9df63274c))

- Ci-cd 8
  ([`5655e90`](https://github.com/EHylands/ha-qolsys-panel/commit/5655e90a9887d540dbec2279433a5a58ca2fda44))

- Ci-cd 9
  ([`10196c8`](https://github.com/EHylands/ha-qolsys-panel/commit/10196c8b3f4ba47169f877990293123ac025ecc9))

- Create ci-cd pipeline
  ([`9717526`](https://github.com/EHylands/ha-qolsys-panel/commit/971752645783387900a277629b1971e6a09661f7))


## v0.5.0-beta.10 (2026-05-02)


## v0.5.0-beta.9 (2026-05-02)


## v0.5.0-beta.8 (2026-04-27)


## v0.5.0-beta.7 (2026-04-20)


## v0.5.0-beta.6 (2026-04-13)


## v0.5.0-beta.5 (2026-04-13)


## v0.5.0-beta.4 (2026-04-13)


## v0.5.0-beta.3 (2026-04-12)


## v0.5.0-beta.2 (2026-04-12)


## v0.5.0-beta.1 (2026-04-12)


## v0.5.0 (2026-04-12)


## v0.4.5 (2026-03-28)


## v0.4.4 (2026-03-27)


## v0.4.4-beta.7 (2026-03-27)


## v0.4.4-beta.6 (2026-03-27)


## v0.4.4-beta.5 (2026-03-27)


## v0.4.4-beta.4 (2026-03-24)


## v0.4.4-beta.3 (2026-03-22)


## v0.4.4-beta.2 (2026-03-22)


## v0.4.4-beta.1 (2026-03-20)


## v0.4.4 (2026-03-20)


## v0.4.3 (2026-03-10)


## v0.4.2 (2026-03-08)


## v0.4.2-beta.5 (2026-03-08)


## v0.4.2-beta.4 (2026-03-07)


## v0.4.2-beta.3 (2026-03-07)


## v0.4.2-beta.2 (2026-03-07)


## v0.4.2-beta.1 (2026-03-07)


## v0.4.2 (2026-03-06)

### Documentation

- Add Media Player (TTS) to supported entities in README
  ([`eb0f4c7`](https://github.com/EHylands/ha-qolsys-panel/commit/eb0f4c7aadd04a7fb7ec0bfa7a54979516606b38))


## v0.4.1 (2026-03-04)


## v0.4.1 (2026-03-04)


## v0.4.0 (2026-03-02)


## v0.4.0-beta.28 (2026-03-02)


## v0.4.0-beta.27 (2026-02-28)


## v0.4.0-beta.26 (2026-02-28)


## v0.4.0-beta.25 (2026-02-26)


## v0.4.0-beta.24 (2026-02-25)


## v0.4.0-beta.23 (2026-02-25)


## v0.4.0-beta.22 (2026-02-24)


## v0.4.0-beta.21 (2026-02-24)


## v0.4.0-beta.20 (2026-02-23)


## v0.4.0-beta.19 (2026-02-23)


## v0.4.0-beta.18 (2026-02-23)


## v0.4.0-beta.17 (2026-02-23)


## v0.4.0-beta.16 (2026-02-22)


## v0.4.0-beta.15 (2026-02-22)


## v0.4.0-beta.14 (2026-02-20)


## v0.4.0-beta.13 (2026-02-20)


## v0.4.0-beta.12 (2026-02-19)


## v0.4.0-beta.11 (2026-02-19)


## v0.4.0-beta.10 (2026-02-15)


## v0.4.0-beta.9 (2026-02-05)


## v0.4.0-beta.8 (2026-02-05)


## v0.4.0-beta.7 (2026-02-05)


## v0.4.0-beta.6 (2026-02-03)


## v0.4.0-beta.4 (2026-02-02)


## v0.4.0-beta.3 (2026-02-02)


## v0.4.0-beta.2 (2026-02-02)


## v0.4.0-beta.1 (2026-02-02)


## v0.4.0 (2026-02-01)


## v0.3.0 (2026-01-28)


## v0.3.0-beta.10 (2026-01-25)


## v0.3.0-beta.9 (2026-01-25)


## v0.3.0-beta.8 (2026-01-24)


## v0.3.0-beta.7 (2026-01-24)


## v0.3.0-beta.6 (2026-01-21)


## v0.3.0-beta.5 (2026-01-19)


## v0.3.0-beta.4 (2026-01-18)


## v0.3.0-beta.3 (2026-01-18)


## v0.3.0-beta.2 (2026-01-18)


## v0.3.0-beta.1 (2026-01-17)


## v0.3.0 (2026-01-15)


## v0.2.7 (2026-01-14)


## v0.2.6 (2026-01-11)


## v0.2.5 (2026-01-11)


## v0.2.4 (2026-01-10)


## v0.2.3 (2026-01-09)


## v0.2.2 (2026-01-09)


## v0.2.0 (2026-01-09)


## v0.2.1 (2026-01-08)


## v0.1.0 (2026-01-08)


## v0.0.24-beta.34 (2026-01-08)


## v0.0.24-beta.33 (2026-01-05)


## v0.0.24-beta.32 (2026-01-05)


## v0.0.24-beta.31 (2026-01-05)


## v0.0.24-beta.30 (2026-01-04)


## v0.0.24-beta.29 (2026-01-03)


## v0.0.24-beta.28 (2026-01-03)


## v0.0.24-beta.27 (2026-01-02)


## v0.0.24-beta.26 (2026-01-02)


## v0.0.24-beta.24 (2026-01-02)


## v0.0.24-beta.23 (2026-01-02)


## v0.0.24-beta.22 (2026-01-01)


## v0.0.24-beta.21 (2026-01-01)


## v0.0.24-beta.20 (2026-01-01)


## v0.0.24-beta.18 (2026-01-01)


## v0.0.24-beta.16 (2025-12-30)


## v0.0.24-beta.15 (2025-12-30)


## v0.0.24-beta.14 (2025-12-30)


## v0.0.24-beta.13 (2025-12-30)


## v0.0.24-beta.12 (2025-12-29)


## v0.0.24-beta.11 (2025-12-28)


## v0.0.24-beta.9 (2025-12-26)


## v0.0.24-beta.8 (2025-12-26)


## v0.0.25-beta.6 (2025-12-26)


## v0.0.24-beta.5 (2025-12-24)


## v0.0.24-beta.4 (2025-12-24)


## v0.0.24-beta.3 (2025-12-24)


## v0.0.24-beta.2 (2025-12-24)


## v0.0.24-beta.1 (2025-12-23)


## v0.0.24 (2025-12-23)


## v0.0.23 (2025-12-23)


## v0.0.23-beta.1 (2025-12-21)


## v0.0.23 (2025-12-21)


## v0.0.22 (2025-12-21)


## v0.0.22-beta.3 (2025-12-13)


## v0.0.22-beta.2 (2025-12-13)


## v0.0.22 (2025-12-10)


## v0.0.21 (2025-12-09)


## v0.0.20 (2025-12-08)


## v0.0.19 (2025-12-05)


## v0.0.19-beta.4 (2025-11-20)


## v0.0.19-beta.3 (2025-11-20)


## v0.0.19-beta.2 (2025-11-19)


## v0.0.19-beta.1 (2025-11-19)


## v0.0.19 (2025-11-19)


## v0.0.18 (2025-11-12)


## v0.0.17 (2025-11-11)


## v0.0.16 (2025-11-11)


## v0.0.15 (2025-11-10)


## v0.0.14 (2025-11-09)


## v0.0.13 (2025-11-09)


## v0.0.12 (2025-11-09)


## v0.0.11 (2025-11-08)


## v0.0.10 (2025-11-08)


## v0.0.9 (2025-11-08)


## v0.0.8 (2025-11-08)


## v0.0.7 (2025-10-31)

### Bug Fixes

- Complete thermostat climate control implementation
  ([`374b58f`](https://github.com/EHylands/ha-qolsys-panel/commit/374b58fb8f4719b365209a1f51d643cdf4528a2d))


## v0.0.6 (2025-10-28)


## v0.0.6-beta.8 (2025-10-28)


## v0.0.6-beta.7 (2025-10-28)


## v0.0.6-beta.4 (2025-10-28)


## v0.0.6-beta.3 (2025-10-27)


## v0.0.6-beta.2 (2025-10-27)


## v0.0.6-beta.1 (2025-10-27)


## v0.0.6 (2025-10-27)


## v0.0.5 (2025-10-27)


## v0.0.4 (2025-10-27)


## v0.0.3 (2025-10-27)


## v0.0.2 (2025-10-27)


## v0.0.1 (2025-10-21)

- Initial Release
