# On-device asymmetry on mole photos

Issue #59 is a benchmark for full PAD-UFES-20 photos as captured. Users provide no ruler, tracing, crop, box, or prescribed framing.

The [cohort manifest](cohort.json) excludes 524 patients with a PAD-UFES-20 photo named in earlier studies. This removes 119 of 296 mole photos. The remaining 177 eligible photos cover 163 spots from 144 patients. The fixed hash selects one image per spot, for 163 test photos. Diagnosis is used only to select eligible photos.

The [frozen arms](arms.json) are the majority answer, the full-photo model, Gemma 4 receiving the image first and a single asymmetry question second, and v3Nano using the site's shipped request. The benchmark passes when balanced accuracy reaches 70% and the arm gets more answers right than the majority baseline. Abstentions on images with agreed labels count as misses.

The [outline review plan](outline-review-plan.json) fixes the existing prompt and two independently shuffled orders. Both blinded review passes and both offline Chrome runs finished. [Results](RESULTS.md) and [scores](scores.json) record the outcome and link the request-boundary evidence.

Images come from [PAD-UFES-20 by Pacheco et al.](https://data.mendeley.com/datasets/zr7vgbcyr2/1), DOI 10.17632/zr7vgbcyr2.1, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
