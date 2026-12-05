# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab LSC — design and analysis of dish feeds for the L, S and C bands (23/13/9/6 cm, free frequency 1.2-9.5 GHz).

Knowledge base: W1GHZ Online Microwave Antenna Book (Paul W1GHZ), OE2IGL design guides (Gerald OE2IGL),
Kildal, Milligan, Baars. See docs/KNOWLEDGE_BASE.md.
"""
from . import waveguide, reflector, patterns, efficiency, horns, cassegrain, noise  # noqa: F401

__version__ = "0.2.1"

# name shown to the user, and the folder name of settings / documents (FeedLab LSC must live next to FeedLab on the
# same PC: different folders, AppId and shortcuts)
APP_NAME = "FeedLab LSC"
APP_DIR = "FeedLab-LSC"
