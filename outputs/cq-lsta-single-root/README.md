# Single-root specification audit

`audit.csv` lists each current `.slsta` file, the original and current root counts, and the number of distinct classical–quantum configurations checked for every converted file.

`convert.py` constructs a single root, assigning colors to branches through the Boolean stem and using synchronized selectors for quantum alternatives. It checks the accepted labeled trees before and after conversion, ignoring colors and preserving amplitude expressions, constants, and constraints. It preserves the original files as `.slsta.legacy`. Run `python3 outputs/cq-lsta-single-root/convert.py` to repeat the audit.

Color reindexing can change same-color inclusion verdicts. The historical benchmark logs refer to the original specifications. The `single-root/LF-GHZ-n8-xor-forget` example in the smoke directory uses the current format end to end.
