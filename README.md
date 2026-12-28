# 天坛营造记 · 木石与天光

**用 Python 和 Blender 从零搭起北京天坛祈年殿。** 这是一部可以拆开重拍的开源三维纪录片。建模代码、三维模型和 91 个分镜都在这里。 [English](README.en.md)

[![从白石栏杆到三重蓝瓦，祈年殿三维渲染全景。点击查看 6000 × 4000 大图。](docs/daylight/images/marble-B.webp)](docs/daylight/full/marble.webp?raw=true)

**[▶ 看 11 分钟有声正片](https://www.youtube.com/watch?v=YMZwzL-V8iw)**　·　[在 X 分 5 段看](https://x.com/kelaocai/status/2134939030064369868)　·　[下载三维模型](#直接下载三维模型)

三重屋檐伸出这么远，靠什么托住？先把蓝瓦拿掉，看看下面的木头是怎么搭起来的。

[![屋顶营造动画。檩木连成环，椽子向外排开，望板逐块铺上。点击播放正片。](docs/images/roof.webp)](https://www.youtube.com/watch?v=YMZwzL-V8iw)

[下载 54 秒屋顶营造动画](examples/roof.mp4?raw=true)（720p，7.9 MB，中文字幕，无声） · [从第 52 镜看木构分解](docs/SHOTS.md#11从斗口到屋檐)

## 如果这一镜由你来拍

<a href="https://kelaocai.github.io/tiantan/daylight/?lang=zh&amp;mode=M#rafter"><img src="docs/daylight/images/rafter-M.webp" width="52%" alt="蓝琉璃瓦、滴水与椽头，点击对照材质变化"></a>
<a href="docs/daylight/full/angle.webp?raw=true"><img src="docs/daylight/images/angle-B.webp" width="46.2%" alt="光照下的朱漆隔扇，点击查看 4824 × 3618 大图"></a>

**[试着给蓝瓦换一束光](https://kelaocai.github.io/tiantan/daylight/?lang=zh&mode=M#rafter)**。拖动白线，盯住檐下那道金线。按 `M` 看只改材质的版本，再按 `B` 加上新的光影。哪一版更适合做特写？

[换到全景看天光](https://kelaocai.github.io/tiantan/daylight/?lang=zh#marble) · [放大看朱漆隔扇](docs/daylight/full/angle.webp?raw=true) · [用 Blender 渲出自己的第一张图](docs/daylight/README.md)

**试着让凤凰提前两秒出场。** 下面三个镜头已经备好。把盘龙那一镜的结束帧从 `108` 改到 `60`，再看一遍，节奏有什么不同？

<a href="shots/boards"><img src="examples/stills/boards.jpg" width="32%" alt="铺望板"></a>
<a href="shots/dragon"><img src="examples/stills/dragon.jpg" width="32%" alt="盘龙特写"></a>
<a href="shots/bird"><img src="examples/stills/bird.jpg" width="32%" alt="凤凰出场"></a>

[直接试剪这三个镜头](#剪一段自己的样片) · [浏览全部 91 个分镜](docs/SHOTS.md) · [在 Blender 里换机位](docs/SCENE.md#在-blender-中调整机位)

## 一键开箱

**只想先看看？** 点开下表任一入口就能在浏览器里体验，无需安装 Python 或 Blender。

| 想看什么 | 从这里开始 |
|---|---|
| 一座殿怎么从第一根柱子搭到屋顶 | [翻看 20 章分镜，点镜名看工程，点资料编号查出处](docs/SHOTS.md) |
| 一百多年间，祈年殿哪里变了 | [把 1900 年和 2024 年的照片并排看](https://kelaocai.github.io/tiantan/?lang=zh#A02+E119) |
| 龙在上还是凤在上，隔一个开间会变吗 | [对照实拍、SVG 画稿和三维模型](https://kelaocai.github.io/tiantan/motifs/?lang=zh) |

想下次接着拍？点右上角的 **Star** 收藏项目。如果你发现哪处构件搭错了，欢迎带上镜号和参考图，[一起修这一处](CONTRIBUTING.md)。

## 直接下载三维模型

| 下载 | 大小 | 适合用途 |
|---|---:|---|
| [Blender 完整动画工程](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Blender-v1.0.0.zip) | 400 MB | 91 台相机，10 分钟营造动画。解压后用 Blender 5.3 打开 `Tiantan.blend`。 |
| [轻量 GLB](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Lite-v1.0.0.glb) | 28.6 MB | 浏览落成后的静态建筑群。查看器需支持 `EXT_mesh_gpu_instancing`。 |
| [独立构件包](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Components-v1.0.0.zip) | 314 MB | 10 份可单独打开的 Blender 文件，从一组斗栱到整座祈年殿。 |

[版本说明与校验值](https://github.com/kelaocai/tiantan/releases/tag/v1.0.0) · [模型许可 · CC BY 4.0](LICENSE-CONTENT.md)

## 在电脑上试一试

[下载项目 ZIP](https://github.com/kelaocai/tiantan/archive/refs/heads/main.zip) 并解压。在包含 `tt.py` 的文件夹里打开终端。以下示例使用 Python 3.10–3.12，Windows 上可将 `python3` 换成 `py`。

### 打开离线分镜台

只需 Python。运行下面这条命令，再双击生成的 `renders/index.html`。

```sh
python3 tt.py desk
```

顶部可切换中英文。点「分镜」，搜「龙须」或 `dragon whiskers`，选第 64 镜。打开「逐镜校注」查看复原依据，或[试试选段和导出笔记](docs/EDITING.md#使用离线分镜台)。

### 剪一段自己的样片

装好 [FFmpeg](https://ffmpeg.org/download.html)（含 ffprobe 和 libx264）后运行下方命令。项目自带三个镜头，无需安装 Blender。

```sh
python3 tt.py demo
```

打开 `renders/workbench.mp4`，就能看到一段约 10.7 秒的样片，画面从屋顶的木板切到藻井里的盘龙和凤凰。中文字幕在同名的 `.srt` 文件里。

用文本编辑器打开 [edits/workbench.json](edits/workbench.json)，把 `dragon` 下的 `"end": 108` 改成 `"end": 60`，保存后再运行一次 `python3 tt.py demo`。改回 `108` 并重新运行，即可恢复原剪辑。

<details>
<summary>查复原依据 · 111 条图像考据与 87 条纹样判读</summary>

## 祈年殿图像考据

**[打开祈年殿纹样考据](https://kelaocai.github.io/tiantan/motifs/?lang=zh)** · [GitHub 图文版](docs/atlas/motifs/README.md)

龙在上，还是凤在上？沿着祈年殿往旁边挪一个开间，答案就变了。对照实拍、13 份 SVG 画稿和 30 张建模示例，逐条查阅 87 条判读的出处和推绘依据。

**[在线打开图册](https://kelaocai.github.io/tiantan/?lang=zh)** · [GitHub 图文版](docs/atlas/README.md) · [下载离线版](https://kelaocai.github.io/tiantan/tiantan-atlas.zip)

[把 1900 年和 2024 年放在一起看](https://kelaocai.github.io/tiantan/?lang=zh#A02+E119)，或放大看看[石栏下的龙和凤](https://kelaocai.github.io/tiantan/?lang=zh#F127+F124)。图册按部位整理了 111 条中英考据，39 张图版可放大、并排对照。每条都可回查出处，附图各自标明作者与许可。

</details>

## 继续创作

[改字幕与剪辑](docs/EDITING.md) · [在 Blender 里调整机位](docs/SCENE.md#在-blender-中调整机位) · [核对史料](docs/EVIDENCE.md) · [参与共建](CONTRIBUTING.md)

开源工程包含建模代码、镜头和文稿，对应 **10 分钟版（20 章、91 镜）**。完整成片、配音、配乐、字体文件及第三方原图未随仓库发布。部分施工过程依据史料推演。

制作方法受 Krish Nerkar 的 [sagrada-familia](https://github.com/krishnerkar/sagrada-familia) 启发。代码采用 [MIT](LICENSE)，原创图形和文字采用 [CC BY 4.0](LICENSE-CONTENT.md)。[使用范围及致谢](NOTICE.md)
