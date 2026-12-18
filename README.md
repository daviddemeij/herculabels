# Herculabel

Every published Herculaneum ink annotation, on the 8.64 / 9.36 µm prize scans, in 3D and 2D.

Ink labels for Herculaneum scroll CT scans, gathered from every zone awarded a First Letters Prize and from the public
hand-labelled sources, in one format, with the provenance of every label point marked.

Status: in preparation for the December 2026 Progress Prizes. Not released yet.

## Shelves

| Shelf | For | Content |
| :--- | :--- | :--- |
| `2d` | readers of flattened surface volumes | per surface: the tifxyz mesh, ink, vouched and halo masks on its canvas |
| `3d` | readers of the native volume | label polylines in level-0 voxels (stos label format plus `normals_zyx`, `canvas`, `category`, `zone`) |
| `3d_prize` | the 3D Ink Detection Prize | the `3d` shelf without any polyline reaching floor(2Z/3) - 512 on a Grand Prize volume, and without evaluation zones |

Each shelf is split by scan series (`8.64um`: 8.64 µm / 116 keV; `9.36um`: 9.362-9.366 µm / 113 keV), then by scroll and zone.

## Provenance categories

| Category | Evidence | Labels |
| :--- | :--- | :--- |
| A | strokes drawn by a person, and the blank that person vouched for | ink, no_ink |
| A2 | strokes painted with a model's help and approved by a person | ink, no_ink |
| B | the winners' ink map kept only inside letters the papyrologists read | ink |
| C | the winners' ink map over their whole surface | ink |
| D | the band around a drawn stroke that nobody labelled (never a negative) | unlabelled |
| E | papyrus behind and air in front of the written face, where the CT shows the face | no_ink, air |
| F | the traced surface itself, as reference geometry | none |

## Zones

To be filled from `library/catalogue.py` when the shelves are built: scroll, volume, winners, licence of the source, role
(training or evaluation), categories present, counts.

## How this work was done

The code was written with the assistance of a language model (Claude, Anthropic) under the author's direction; the
author reviewed the labels on plates, takes responsibility for the content and approved the release.

## Licence

To be set: code and data licences.
