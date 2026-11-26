# Visual review before inference

The seven retained readability crop PNGs were inspected before writing the prompt or requesting any asymmetry answer. These are informal Codex visual observations, not owner labels, medical findings, independent reference annotations or data provided to Nano.

| Image | Visible features for later grounding review |
| --- | --- |
| G1 | Compact rounded brown outline; darker central area and visible skin creases. |
| G2 | Rounded/oval dark brown spot with a softer peripheral edge; fine pale lines across its surface. |
| G3 | Rounded dark raised-looking spot; directional highlight and shadow can affect apparent pigmentation. |
| G4 | Pale brown rounded, slightly vertical outline; surface texture and low contrast at the periphery. |
| G5 | Broad connected patch with several unequal lobes, indentations and darker areas distributed unevenly. All connected parts must remain in the crop. |
| G6 | Rounded brown outline with dark branching surface lines; outline and internal texture should be distinguished. |
| G7 | Small rounded dark spot with a highlight and surrounding skin creases; lighting can resemble pigment differences. |

The set has a marked contrast between G5's lobed outline and the other broadly round/oval outlines. It is not a balanced benchmark and does not contain independently labelled uncertain examples. A plausible label alone does not establish that the stated reason is grounded.

Both crop conditions, the complete prompt and the numerical sampling settings are fixed before the first batch. The tighter crops reduce context without changing source pixels. The existing readability extension is reused unchanged; its button/status wording is only harness UI and is not supplied to the model.

The seven prepared tighter PNGs were also inspected before inference. Every connected spot is complete and has surrounding skin visible. G5 retains a small ruler corner at the lower right; the other tighter crops exclude the ruler. G2 and G7 have softer transitions into surrounding skin, but neither spot is cut by the frame. Pixel equality with each original JPEG region was verified during preparation.
