# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab LSCX — design and analysis of dish feeds for the L, S and C bands (23/13/9/6 cm, free frequency 1.2-10.5 GHz) and, on 3 cm, like FeedLab.

Knowledge base: W1GHZ Online Microwave Antenna Book (Paul W1GHZ), OE2IGL design guides (Gerald OE2IGL),
Kildal, Milligan, Baars. See docs/KNOWLEDGE_BASE.md.
"""
from . import waveguide, reflector, patterns, efficiency, horns, cassegrain, noise  # noqa: F401

__version__ = "0.4.0"

# name shown to the user, and the folder name of settings / documents (FeedLab LSCX must live next to FeedLab on the
# same PC: different folders, AppId and shortcuts)
APP_NAME = "FeedLab LSCX"
APP_DIR = "FeedLab-LSC"      # kept with the name FeedLab LSCX: settings, projects and simulations stay where they are
