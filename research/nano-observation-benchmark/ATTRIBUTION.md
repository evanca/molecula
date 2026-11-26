# Image sources

## ISIC 2024 Permissive Training Input

The archive photos come from the first 5,000 frozen rows of the [ISIC 2024 Permissive Training Input](https://isic-archive.s3.amazonaws.com/challenges/2024/ISIC_2024_Permissive_Training_Input.zip). The [existing sample manifest](../nano-isic-5000-evaluation/data/sample.json) lists each image's attribution, license and original JPEG hash. The [archive attribution](../nano-isic-5000-evaluation/data/ATTRIBUTION.txt) and [license](../nano-isic-5000-evaluation/data/LICENSE.txt) apply. The sheets use resized archive crops with anonymized handles. The joined review records map the handles back to the image IDs.

## PAD-UFES-20

Andre G. C. Pacheco and colleagues, *PAD-UFES-20: a skin lesion dataset composed of patient data and clinical images collected from smartphones*, version 1, Mendeley Data, DOI 10.17632/zr7vgbcyr2.1. [Dataset and full author list](https://data.mendeley.com/datasets/zr7vgbcyr2/1). Distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The twelve prepared images retain their framing. EXIF orientation was applied, dimensions were capped at 1,280 pixels per side, and embedded metadata was removed. [Phone provenance](phone-provenance.json) records original and prepared hashes and identifies the mirror used for retrieval.
