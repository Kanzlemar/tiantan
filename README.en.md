# Building the Temple of Heaven · Timber, Stone and Light

[简体中文](README.md) · **English**

What holds up the sweeping eaves of Beijing’s Hall of Prayer for Good Harvests? This open-source 3D documentary follows the build from the first column to the last blue roof tile. Pick a shot to explore or cut your own sequence.

**[Watch the 11-minute film](https://www.youtube.com/watch?v=YMZwzL-V8iw)** · [Get the 3D models](#download-the-3d-models) · [Compare the renders](https://kelaocai.github.io/tiantan/daylight/?lang=en#marble) · [Render your first still](docs/daylight/README.en.md)

[![A 3D view from the north-east, past the water-stained stone terrace and vermilion doors to the three tiers of blue tiles. Open the 6000 × 4000 render.](docs/daylight/images/marble-B.webp)](docs/daylight/full/marble.webp?raw=true)

**From the stone terrace to the finial** · [Full size · 6000 × 4000](docs/daylight/full/marble.webp?raw=true) · [Drag the divider to compare the light](https://kelaocai.github.io/tiantan/daylight/?lang=en#marble)

<a href="https://kelaocai.github.io/tiantan/daylight/?lang=en&amp;mode=M#rafter"><img src="docs/daylight/images/rafter-M.webp" width="52%" alt="Glazed tiles, drip ends and rafters. Compare the surface finishes."></a>
<a href="docs/daylight/full/angle.webp?raw=true"><img src="docs/daylight/images/angle-B.webp" width="46.2%" alt="Vermilion lattice doors in sunlight. Open the 4824 × 3618 still."></a>

[Glazed tiles and rafters](https://kelaocai.github.io/tiantan/daylight/?lang=en&mode=M#rafter) · [Full-size lattice doors](docs/daylight/full/angle.webp?raw=true)

Can you still trace the gold lines under the eaves when the light changes? Drag the divider in **the wide view and the close-up of the tiles**. Change the materials, the light or both. Each view links to reference photographs and explains which details were inferred.

<details>
<summary>See how the roof goes together</summary>

[![Rafters fan out over the circular frame of the hall and boards cover the roof. Click to download the excerpt.](docs/images/roof.webp)](examples/roof.mp4?raw=true)

</details>

**[Download a 54-second clip](examples/roof.mp4?raw=true)** (720p, 7.9 MB, Chinese subtitles, silent) · [Watch the 11-minute film with sound on X in five parts](https://x.com/kelaocai/status/2134939030064369868)

## Visual atlas of the Hall of Prayer

**[Explore the motifs](https://kelaocai.github.io/tiantan/motifs/?lang=en)** · [Read on GitHub](docs/atlas/motifs/README.en.md)

Which comes first, the dragons or the phoenixes? Move one bay to the side and the order reverses. Compare photographs, 13 SVG drawings and 30 model studies. Each of the 87 entries explains what can be established and what remains open.

**[Open the interactive atlas](https://kelaocai.github.io/tiantan/?lang=en)** · [Browse on GitHub](docs/atlas/README.en.md) · [Download the offline ZIP](https://kelaocai.github.io/tiantan/tiantan-atlas.zip)

Compare [the hall in 1900 and 2024](https://kelaocai.github.io/tiantan/?lang=en#A02+E119) or zoom in on [the dragon and phoenix spouts](https://kelaocai.github.io/tiantan/?lang=en#F127+F124). Explore 111 bilingual notes by subject, with sources for every entry and 39 credited plates you can view side by side.

## Download the 3D models

| Download | Size | What you get |
|---|---:|---|
| [Animated Blender scene](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Blender-v1.0.0.zip) | 400 MB | 91 cameras and 10 minutes of construction animation. Extract and open `Tiantan.blend` in Blender 5.3. |
| [Lightweight GLB](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Lite-v1.0.0.glb) | 28.6 MB | Static temple complex for viewers supporting `EXT_mesh_gpu_instancing`. |
| [Component kit](https://github.com/kelaocai/tiantan/releases/download/v1.0.0/Tiantan-Components-v1.0.0.zip) | 314 MB | 10 independent Blender files, from one bracket set to the Hall of Prayer. |

[Release notes and checksums](https://github.com/kelaocai/tiantan/releases/tag/v1.0.0) · [Model licence · CC BY 4.0](LICENSE-CONTENT.en.md)

## Explore the storyboard in your browser

[Browse all 91 shots](docs/SHOTS.en.md) or [jump to shot 52](docs/SHOTS.en.md#11-from-the-notch-to-the-eaves) to see how the roof takes shape. Read the narration and check the sources alongside each still. Click a shot title for its files or a reference code for the source.

The storyboard and guides are available in English and Chinese. The film and its timed captions are in Chinese.

## Try it on your computer

[Download the project ZIP](https://github.com/kelaocai/tiantan/archive/refs/heads/main.zip), unzip it and open a terminal in the folder containing `tt.py`. Use Python 3.10–3.12. On Windows, you can use `py` in place of `python3`.

### Open the offline storyboard

All you need is Python. Run this command, then double-click `renders/index.html`.

```sh
python3 tt.py desk
```

Choose **English** if needed. In **Shots**, search for `dragon whiskers` and select shot 64. Open **Notes** to see how the carving was reconstructed. [Try trimming a clip and exporting notes](docs/EDITING.en.md#use-the-offline-storyboard).

### Make your first cut

Install [FFmpeg](https://ffmpeg.org/download.html) with ffprobe and libx264, then run the command below. It uses three bundled clips, so you can skip Blender.

```sh
python3 tt.py demo
```

Play `renders/workbench.mp4` to see a 10.7-second sequence of the roof boards, dragon and phoenix. The Chinese subtitles are in `renders/workbench.srt`.

**Try bringing the phoenix in two seconds earlier.** Open [edits/workbench.json](edits/workbench.json) in a text editor. Under `dragon`, change `"end": 108` to `"end": 60`, save and rerun `python3 tt.py demo`. Change it back to `108` and rerun the command to restore the original cut.

## Go further

[Edit subtitles and shots](docs/EDITING.en.md) · [Move the camera in Blender](docs/SCENE.en.md#move-the-camera-in-blender) · [Review the evidence](docs/EVIDENCE.en.md) · [Contribute](CONTRIBUTING.en.md)

The model code, shot files and scripts cover the **10-minute edition with 20 chapters and 91 shots**. The full film, narration audio, music, font files and original third-party image files are excluded. Atlas previews carry individual credits and terms. Some construction sequences are interpretations of historical evidence.

Krish Nerkar’s [sagrada-familia](https://github.com/krishnerkar/sagrada-familia) inspired the workflow. [MIT](LICENSE) covers the code and [CC BY 4.0](LICENSE-CONTENT.en.md) covers original artwork and text. [Credits and usage notes](NOTICE.en.md)
