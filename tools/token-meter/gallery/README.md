# Local AI Token Meter · Theme gallery

Choose **Theme** and select a preset, or open a JSON link below and choose **Download raw file** on GitHub. Then **Theme → Import → Apply**. In the ZIP the JSON files are already in this folder. All previews use synthetic data. Switch back with **Default → Apply**.

| Default · original | Daylight · light |
|:---:|:---:|
| ![Default](default.png) | ![Daylight](daylight.png) |
| [Default JSON](default.json) | [Daylight JSON](daylight.json) |

| Orchid · violet | Bridge · retro console |
|:---:|:---:|
| ![Orchid](orchid.png) | ![Bridge](bridge.png) |
| [Orchid JSON](orchid.json) | [Bridge JSON](bridge.json) |

These four starter themes are by Strix Halo AI Lab. Bridge needs the layout-aware widget in this package. The dial shows local output divided by local plus known cloud output for the selected period. No output shows a dash. The side labels are decorative. No reference artwork or fonts are bundled.

## Submit a community theme

1. Fork the repository. In `tools/token-meter` run `python -I -B widget.pyw --demo`. Choose **Theme**, make the palette and choose Classic or Bridge. Export `your-name.json` and apply it. Use a short lower-case slug with digits or hyphens, not a private account name.
2. Save just the demo widget as `your-name.png` (under 1 MiB). Remove metadata. Check that the **DEMO** label is visible and no desktop, personal information or real usage appears. Use your own design; no external assets, scripts or logos.
3. Put both files here. Under Community below, add a heading with your chosen public credit, embed your PNG and link your JSON using the same relative link format as the starter entries. Add the exact two paths as exceptions in the root `.gitignore`, matching the starter files; never allow all JSON files.
4. From `tools/token-meter` run `python -I -B check_gallery.py`, inspect the files and [open a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request-from-a-fork). Include only the two files, this index and the two ignore exceptions. Confirm your JSON is MIT and your preview CC BY 4.0. Maintainers should review the image, rights and data before merging. Validation is not a privacy guarantee.

[Widget guide](../../../docs/token-meter.md) · [MIT](../LICENSE) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Community

Space for original contributions.
