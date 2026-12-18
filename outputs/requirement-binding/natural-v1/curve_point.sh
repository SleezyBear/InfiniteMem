#!/bin/bash
# Learning-curve point for one snapshot: margins + bias-0 sweep on open boards, and whole-history xconv-dev.
S=$1; D=outputs/requirement-binding/natural-v1; P=./.venv/Scripts/python.exe
$P -X utf8 -B $D/capture_margins.py $S new-natural natural continuation-dev convomem-dev retained > /dev/null
$P -X utf8 -B $D/margin_sweep.py $S new-natural natural continuation-dev convomem-dev retained | awk '{print $1, $2, $9, $(NF-1)}'
$P -X utf8 -B $D/xdev_selection.py $S
