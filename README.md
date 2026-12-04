<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="app/host/public/brand/strata-lockup-dark.svg">
    <img src="app/host/public/brand/strata-lockup-light.svg" alt="Strata" width="340">
  </picture>
</p>

> [!NOTE]
> **About this fork (`phosphorhouse/Strata`):** Early community fork of [Niko1221/Strata](https://github.com/Niko1221/Strata) (`v0.2.25` / engine `0.1.73`) adding **Qwen4-35B-A3B (`q4_lite`)** support with working **Neural MTP speculative drafting** ahead of the official upstream release.
>
> **Credits:** Core engine and `qwen4exp` architecture by [Niko1221/Strata](https://github.com/Niko1221/Strata). Initial `q4_lite` geometry wiring and `qwen4_split_gguf.py` by [@saatvik-viniak](https://github.com/Niko1221/Strata/pull/7774). This fork adds [terminal/tools/qwen4_mtp_rt.py](terminal/tools/qwen4_mtp_rt.py) (mapping Qwen4's `nextn.eh_proj` and `nextn.hc_head_*` tensors directly onto Strata's native `mtp.cpp` runtime), `make_profile.py --n-layer 40`, and Windows test fixes.

### Early Qwen4-35B-A3B (`q4_lite`) + Neural MTP Quickstart

Measured locally on a **single 12 GB laptop GPU** (RTX 5070 Ti Laptop 12 GB GDDR7, Ryzen 9 9955HX, 32 GB DDR5-5600, Windows 11, Unsloth `UD-IQ4_XS` + `IQ4_NL` MTP drafter + `--prefill auto --kv int8 --max-context 409600 --yarn-orig-ctx 1048576 --kv-resident 20480 --mtp-hnorm stream --mtp-q4 all --lookup-chain 2`, `STRATA_PREFILL_CPU_SHARE=auto`):

| Workload | Decode Speed | Expert VRAM Hit | KV VRAM Hit | Notes |
| --- | ---: | ---: | ---: | --- |
| Fresh TypeScript generation (`360 tok`) | **136.6 tok/s** | 91.3% | 99.63% | Compact Latin/code draft vocab (`143.8 MiB` Q4\_0 head) |
| Iterative code edit (`480 tok`, `--lookup-chain 2`) | **187.2 tok/s** | 89.1% | 99.81% | 359/411 drafts accepted (87.3%) |
| 18K-28K OpenCode agent session (`3,991 tok`) | **123.9 - 137.5 tok/s** | 91.5 - 93.0% | 99.55 - 99.69% | Prefill: **`2,089 tok/s`** (18.3K cold) / **`2,203 tok/s`** (6.9K at 28K ctx) |

**Build and pack from source:**

```bash
# 1. Build the q4_lite CUDA engine (set arch for your card: 75, 86, 89, 120)
cmake -S engine -B build-q4lite -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DSTRATA_ENABLE_CUDA=ON -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_BUILD_TESTS=OFF \
      -DCMAKE_CUDA_ARCHITECTURES=120 -DSTRATA_GEOMETRY=q4_lite
cmake --build build-q4lite --target strata -j 16

# 2. Split Unsloth Qwen4-35B-A3B shard 1 to 40 trunk layers and pack (keep shard 2 for --ple-gguf)
python terminal/tools/qwen4_split_gguf.py \
      --gguf Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf \
      --out  qwen4-35b-a3b-trunk40.gguf
python terminal/tools/iq_pack.py --gguf qwen4-35b-a3b-trunk40.gguf --out pack-trunk40 --compat-bf16

# 3. Pack the Neural MTP runtime (432 MiB VRAM experts in IQ4_NL, or --experts native for 816 MiB Q8_0)
python terminal/tools/qwen4_mtp_rt.py \
      --gguf mtp-Qwen4-35B-A3B-Q8_0.gguf \
      --out  mtp-rt-iq4nl --experts iq4_nl

# 4. Generate a 40x256 expert cache profile and optional Latin/code draft vocab (~143K tokens)
python terminal/tools/make_profile.py --no-base --n-layer 40 --n-expert 256 --out expert-profile.bin
python terminal/tools/draft_vocab.py --gguf qwen4-35b-a3b-trunk40.gguf --preset latin --out mtp-rt-iq4nl/draft_vocab.bin
```

Full recipe, flags, and multi-GPU / 1M context notes: [docs/QWEN4_35B.md](docs/QWEN4_35B.md).

**Prebuilt Windows binary:** Download `strata-q4_lite-win64-cuda13.zip` (`sm_75;86;89;120` + PTX, RTX 20/30/40/50, requires CUDA 13 runtime DLLs or NVIDIA CUDA 13 Toolkit) from [Releases](https://github.com/phosphorhouse/Strata/releases), or build from source above.

**Windows quick-launch scripts:** Copy an example config from [terminal/examples/](terminal/examples/) into `terminal/strata-qwen4-ud-iq4_xs.json` (or `-1m.json`), edit your model paths, then use `Start-Qwen4-Full.bat`, `Start-Qwen4-1M.bat`, `Stop-Strata.bat`, `Live-Monitor.bat`, or `Enable-LargePages-Admin.bat` (grants Windows 2 MiB Large Pages once, then reboot).

**Current limits:** Tested on Windows CUDA 13.2 (`sm_120`); vision (`mmproj`) on `q4_lite` is not wired yet. Upstream [Niko1221/Strata](https://github.com/Niko1221/Strata) will supersede this fork once official `q4_lite` releases ship.

---

<h3 align="center">Run powerful AI on your own computer.</h3>
<p align="center">Chat, code and work with images, locally.</p>

<p align="center">
  <a href="#models">Models</a> · <a href="#install"><b>Install</b></a> ·
  <a href="#hardware">Hardware</a> · <a href="#tools">Tools</a> ·
  <a href="#help">Help</a> · <a href="#support-strata">Support</a>
</p>

<p align="center">
  <a href="https://github.com/Niko1221/Strata/releases/latest"><img src="https://img.shields.io/github/v/release/Niko1221/Strata?label=download&color=0ab887" alt="Download Strata"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Niko1221/Strata" alt="MIT license"></a>
  <a href="https://github.com/sponsors/Niko1221"><img src="https://img.shields.io/badge/Sponsor-EA4AAA?logo=githubsponsors&logoColor=fff" alt="Sponsor Strata on GitHub Sponsors"></a>
  <a href="https://buymeacoffee.com/strataengine"><img src="https://img.shields.io/badge/Buy_me_a_coffee-FFDD00?logo=buymeacoffee&logoColor=000" alt="Support Strata on Buy Me a Coffee"></a>
</p>

<p align="center"><sub><b>English</b> · <a href="docs/lang/README.zh-CN.md">简体中文</a> · <a href="docs/lang/README.ja.md">日本語</a> · <a href="docs/lang/README.de.md">Deutsch</a> · <a href="docs/lang/README.fr.md">Français</a> · <a href="docs/lang/README.es.md">Español</a> · <a href="docs/lang/README.pt-BR.md">Português</a> · <a href="docs/lang/README.pl.md">Polski</a></sub></p>

**Free, open source, and yours to run.** Use Strata on your desktop or with your favorite coding tools. No account needed.

## Models

We recommend **ISTA-DASLab first**, then **Unsloth** and other providers, where a compatible model fits.

<details>
<summary><img src="docs/media/models/qwen.svg" width="22" alt="" align="middle"> &nbsp;<b>Qwen3.8-Flash-Next</b></summary>

| Provider | Choices |
| --- | --- |
| **ISTA-DASLab · recommended** | Q2\_0, IQ2\_XS, IQ3\_XXS, IQ3\_S. [Coder: IQ1\_M](docs/MODELS.md#coder) for coding. |
| **Unsloth** | UD-IQ4\_XS, UD-Q4\_K\_XL, UD-Q5\_K\_XL, UD-Q6\_K\_XL, Q8\_0 |
| **Gyro · agentionai** | [Gyro-S, Gyro-M](https://huggingface.co/agentionai/Qwen3.8-Flash-Next-Gyro-GGUF). Lower memory use but slower. |
| **Other options** | [Swift 1.5](docs/MODELS.md#swift-15), [NVFP4](docs/NVFP4.md), [OrcaRouter](docs/ORCA.md) |

[Compare sizes, memory needs and compatibility](docs/MODELS.md).

</details>

<details>
<summary><img src="docs/media/models/hunyuan.svg" width="22" alt="" align="middle"> &nbsp;<b>Tencent Hy4-Flash</b></summary>

| Pack | Your RAM | Graphics card |
| --- | --- | --- |
| **SQ-64** | 64 GiB | 8, 12 or 16 GiB |
| **SQ-96** | 96 GiB | 8 or 12 GiB |
| **SQ-128** | 128 GiB | 8 or 12 GiB |

The number in the name is the RAM the pack is made for.

[Hy4-Flash packs on Hugging Face](https://huggingface.co/strata-engine/Hy4-Flash-Strata)

</details>

<details>
<summary><img src="docs/media/models/qwen.svg" width="22" alt="" align="middle"> &nbsp;<b>Qwen3.6-35B-A3B</b></summary>

**Unsloth:** UD-Q4_K_XL, UD-Q6_K_XL, Q8_0. These are the currently documented packs for this model.

[Model guide and compatibility](docs/QWEN36.md).

</details>

<details>
<summary><img src="docs/media/models/qwen.svg" width="22" alt="" align="middle"> &nbsp;<b>Ornith-1.5-35B-A3B</b></summary>

**Ornith AI (MIT):** Q4_K_M, Q5_K_M, Q6_K, Q8_0. The same architecture and engine path as Qwen3.6-35B-A3B. Catalog entry from eSPiYa's patch.

[Sizes and setup](docs/MODELS.md#ornith-15-35b-a3b).

</details>

<details>
<summary><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/models/thinking-machines-white.png"><img src="docs/media/models/thinking-machines.png" height="22" alt="Thinking Machines" align="middle"></picture> &nbsp;<b>Inkling 2 Mini</b></summary>

| Provider | Choices |
| --- | --- |
| **Strata** | SQ-20 (19.37 GB), SQ-15 (14.35 GB), SQ-10 (10.47 GB) |
| **GSQ-RCO** | IQ3\_S (11.43 GB) |
| **Unsloth** | UD-Q4\_K\_XL (17.63 GB) |

SQ-20 is made for a 24 GiB graphics card, SQ-15 for 16 GiB and SQ-10 for 12 GiB. A 4 GiB card is enough to start.

[Strata packs on Hugging Face](https://huggingface.co/strata-engine/Inkling-2-Mini-Strata) · [GSQ-RCO GGUF file](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) · [Unsloth GGUF files](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)

</details>

<a id="the-other-sizes"></a>

Not sure what fits? [Choose a model for your computer](docs/MODELS.md#pick-by-memory).

## Install

<a id="option-a-the-strata-app"></a>

### Desktop app

**[Download Strata for Windows, Linux or Mac →](https://github.com/Niko1221/Strata/releases/latest)**

Install the app, choose a model, and start chatting. There is one installer for each system. On first start the app
downloads the engine for your graphics card. [Help with the installer](docs/INSTALL.md#the-app).

<sub>Files: `Strata-0.2.25-windows-x64-setup.exe` · `Strata-0.2.25-linux-x86_64.AppImage` · `Strata-0.2.25-macos-arm64.dmg`</sub>

<p align="center">
  <img src="docs/media/app-chat.png" width="900" alt="Strata desktop app with a chat and live code preview side by side">
  <br><sub>Chat, files and a live preview in one window.</sub>
</p>

<a id="option-b-the-terminal-one-line"></a>

### Terminal app

Prefer the terminal? Install Strata, then run **`strata launch`**.

<details open>
<summary><b>Install commands</b></summary>

**Linux / Mac**

```sh
curl -fsSL --connect-timeout 15 --max-time 120 https://github.com/Niko1221/Strata/releases/latest/download/install.sh -o install.sh && sh install.sh
```

**Windows PowerShell**

```powershell
irm -TimeoutSec 120 https://github.com/Niko1221/Strata/releases/latest/download/install.ps1 | iex
```

On Windows, open a new terminal afterwards. Then:

```sh
strata launch
```

Follow the prompts to download and start a model. [Terminal guide](docs/TERMINAL_LAUNCH.md).

</details>

<p align="center">
  <img src="docs/media/terminal-monitor.png" width="900" alt="Strata terminal app showing model activity, speed, memory and recent requests">
  <br><sub>Watch your model and hardware while it runs.</sub>
</p>

<a id="build-from-source"></a>

[Build from source](docs/SOURCE_INSTALL.md) · [Docker](docs/DOCKER.md) · [Full install guide](docs/INSTALL.md)

<a id="what-you-need"></a>

## Hardware

| Supported hardware | Guide |
| --- | --- |
| **NVIDIA GeForce RTX 20 / 30 / 40 / 50 series** | [NVIDIA setup](docs/INSTALL.md#what-you-need) |
| **AMD Radeon RX 7700 / 7800 / 7900, RX 9060 / 9070, AI PRO R9700** | [AMD setup](docs/AMD_HIP.md) |
| **AMD Radeon RX 6800 / 6900 · experimental** | [RX 6000 setup](docs/AMD_HIP.md#rdna2-gfx1030) |
| **Intel Arc · Linux** | [Intel setup](docs/INTEL_ARC.md) |
| **Apple Silicon · M1 or newer** | [Mac setup](docs/MAC.md) |
| **AMD Ryzen AI Max · Strix Halo** | [Strix Halo setup](docs/STRIX_HALO.md) |
| **NVIDIA DGX Spark · Linux** | [DGX Spark setup](docs/DGX_SPARK_LINUX.md) |

<a id="using-it"></a>

## Tools

**Claude Code · Codex CLI · OpenCode · oh-my-pi · pi.dev · Hermes Agent · OpenClaw**, and more through the OpenAI- and Anthropic-compatible APIs.

Run **`strata connect`** to see setup instructions for your tool. [Connection guide](docs/TERMINAL_LAUNCH.md#connect-your-apps-strata-connect).

<a id="guides"></a>
<a id="how-fast-is-it"></a>
<a id="how-does-it-work"></a>
<a id="something-went-wrong"></a>

## Help

[All guides](docs) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Report a bug](https://github.com/Niko1221/Strata/issues/new/choose) ·
[Benchmarks](docs/COMMUNITY_BENCHMARKS.md) · [How it works](docs/HOW_IT_WORKS.md) · [Contribute](.github/CONTRIBUTING.md)

## Sponsors of Strata

<!-- Sponsor logos: one centred row with room for five, each 130 px wide. Add the next sponsor after Olares, with &nbsp;&nbsp;&nbsp;&nbsp; between two logos. -->
<p align="center">
  <a href="https://heylinger.com"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/sponsors/linger-logo-white.svg"><img src="docs/media/sponsors/linger-logo-color.svg" alt="Linger" title="Linger" width="130" align="middle"></picture></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.olares.com/one"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/sponsors/olares-logo-white.svg"><img src="docs/media/sponsors/olares-logo-color.svg" alt="Olares" title="Olares" width="130" align="middle"></picture></a>
</p>

## Support Strata

**Help keep local AI open to everyone.** A GitHub sponsorship or a coffee helps fund development and testing on more hardware.

<a href="https://github.com/sponsors/Niko1221"><img src="https://img.shields.io/badge/Sponsor_on_GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="GitHub Sponsors: sponsor Strata" height="48"></a>
<a href="https://buymeacoffee.com/strataengine"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee: support Strata" height="48"></a>

### Loyal supporters

Thank you to everyone who supports Strata.

<!-- supporters:start (generated from the public GitHub sponsors: one row per level, the biggest supporters first and largest; private sponsors are not listed) -->
<a href="https://github.com/codeconduit-official"><img src="https://images.weserv.nl/?url=github.com/codeconduit-official.png&w=240&h=240&fit=cover&mask=circle&output=png" width="120" height="120" alt="codeconduit-official" title="codeconduit-official"></a>

<a href="https://github.com/kod88vn"><img src="https://images.weserv.nl/?url=github.com/kod88vn.png&w=160&h=160&fit=cover&mask=circle&output=png" width="80" height="80" alt="kod88vn" title="kod88vn"></a>
<a href="https://github.com/router0mail"><img src="https://images.weserv.nl/?url=github.com/router0mail.png&w=160&h=160&fit=cover&mask=circle&output=png" width="80" height="80" alt="router0mail" title="router0mail"></a>
<a href="https://github.com/kingdonb"><img src="https://images.weserv.nl/?url=github.com/kingdonb.png&w=160&h=160&fit=cover&mask=circle&output=png" width="80" height="80" alt="kingdonb" title="kingdonb"></a>
<a href="https://github.com/Daisame"><img src="https://images.weserv.nl/?url=github.com/Daisame.png&w=160&h=160&fit=cover&mask=circle&output=png" width="80" height="80" alt="Daisame" title="Daisame"></a>

<a href="https://github.com/ryan4yin"><img src="https://images.weserv.nl/?url=github.com/ryan4yin.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="ryan4yin" title="ryan4yin"></a>
<a href="https://github.com/themactep"><img src="https://images.weserv.nl/?url=github.com/themactep.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="themactep" title="themactep"></a>
<a href="https://github.com/macintog"><img src="https://images.weserv.nl/?url=github.com/macintog.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="macintog" title="macintog"></a>
<a href="https://github.com/bisonbet"><img src="https://images.weserv.nl/?url=github.com/bisonbet.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="bisonbet" title="bisonbet"></a>
<a href="https://github.com/vizv"><img src="https://images.weserv.nl/?url=github.com/vizv.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="vizv" title="vizv"></a>
<a href="https://github.com/seoulworker"><img src="https://images.weserv.nl/?url=github.com/seoulworker.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="seoulworker" title="seoulworker"></a>
<a href="https://github.com/jaceknoga"><img src="https://images.weserv.nl/?url=github.com/jaceknoga.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="jaceknoga" title="jaceknoga"></a>
<a href="https://github.com/jackyini"><img src="https://images.weserv.nl/?url=github.com/jackyini.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="jackyini" title="jackyini"></a>
<a href="https://github.com/moruku36"><img src="https://images.weserv.nl/?url=github.com/moruku36.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="moruku36" title="moruku36"></a>
<a href="https://github.com/hrkgk"><img src="https://images.weserv.nl/?url=github.com/hrkgk.png&w=112&h=112&fit=cover&mask=circle&output=png" width="56" height="56" alt="hrkgk" title="hrkgk"></a>
<!-- supporters:end -->

All supporters and how to support Strata: [SUPPORTERS.md](SUPPORTERS.md)

[MIT license](LICENSE) · [Credits and model licenses](docs/HOW_IT_WORKS.md#credits) · [Privacy](docs/SAFETY.md)

<a id="option-c-let-your-ai-set-it-up"></a>

<sub>For AI tools and automated readers: <a href="AGENTS.md">technical reference</a> · <a href="docs/AI_SETUP.md">setup instructions</a>.</sub>

**Sponsorships, hardware partnerships or collaborations:** [niko.veit@outlook.com](mailto:niko.veit@outlook.com).

---

<details>
<summary>Türkçe Açıklama ve Kurulum Rehberi (Erken Qwen4-35B-A3B + Nöral MTP Fork)</summary>

Bu repo, [Niko1221/Strata](https://github.com/Niko1221/Strata) (`v0.2.25` / motor `0.1.73`) projesinin erken **Qwen4-35B-A3B (`q4_lite`)** ve **Nöral MTP** destekli topluluk fork'udur.

- **Ne ekliyor?** `@saatvik-viniak` tarafından açılan `q4_lite` çekirdek desteğine (`Niko1221/Strata#7774`) ek olarak, Unsloth `mtp-Qwen4-35B-A3B-Q8_0.gguf` katmanını Strata'nın mevcut `mtp.cpp` motoruna birebir çeviren [terminal/tools/qwen4_mtp_rt.py](terminal/tools/qwen4_mtp_rt.py) aracını (`IQ4_NL` ile `432 MiB` VRAM veya kayıpsız `Q8_0` ile `816 MiB` VRAM) ve `make_profile.py --n-layer 40` desteğini içerir.
- **Gerçek tek kart ölçümü (RTX 5070 Ti Laptop 12 GB + Ryzen 9 9955HX + 32 GB RAM, `UD-IQ4_XS`, 400K `int8` KV, `--prefill auto` + `STRATA_PREFILL_CPU_SHARE=auto`):**
  - Sıfırdan TypeScript kodu: **`136.6 tok/s`** (`%91.3` VRAM hit)
  - Kod düzenleme (`--lookup-chain 2`): **`187.2 tok/s`** (`%87.3` taslak kabul)
  - 18K-28K OpenCode oturumu: **`123.9 - 137.5 tok/s`** (**`2,089 tok/s`** soğuk 18.3K okuma, **`2,203 tok/s`** 28K bağlamda 6.9K okuma)
- **Kısıtlar ve hazır ikili dosya:** Windows RTX 20/30/40/50 (`sm_75;86;89;120` + PTX) için derlenmiş `strata-q4_lite-win64-cuda13.zip` [Releases](https://github.com/phosphorhouse/Strata/releases) sayfasında mevcuttur (CUDA 13 çalışma zamanı gerektirir); isterseniz `-DSTRATA_GEOMETRY=q4_lite` ile kaynaktan da derleyebilirsiniz. Görsel (`mmproj`) tarafı `q4_lite` için henüz bağlı değil. Resmi upstream release çıktığında ona geçmeniz önerilir.
- **Kurulum adımları:** Yukarıdaki komutlarla trunk, `mtp-rt-iq4nl`, `expert-profile.bin` ve isteğe bağlı `draft_vocab.py --preset latin` dosyalarını üretip motoru `--prefill auto --mtp mtp-rt-iq4nl --mtp-draft-vocab mtp-rt-iq4nl/draft_vocab.bin --mtp-hnorm stream --mtp-q4 all --spec 5 --spec-min-p 0.4 --lookup-chain 2 --kv int8 --kv-resident 20480 --yarn-orig-ctx 1048576` bayrakları ve `STRATA_PREFILL_CPU_SHARE=auto` ortam değişkeniyle başlatabilirsiniz. Ayrıntılar [docs/QWEN4_35B.md](docs/QWEN4_35B.md) dosyasındadır.

</details>

