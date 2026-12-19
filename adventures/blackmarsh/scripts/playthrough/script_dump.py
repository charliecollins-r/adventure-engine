#!/usr/bin/env python3
"""Blackmarsh: the shared tools/playthrough/script_dump.py for this adventure.   python3 adventures/blackmarsh/scripts/playthrough/script_dump.py <out.md>"""
import os, runpy, sys
sys.argv = [sys.argv[0], 'blackmarsh', *sys.argv[1:]]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools/playthrough/script_dump.py'), run_name='__main__')
