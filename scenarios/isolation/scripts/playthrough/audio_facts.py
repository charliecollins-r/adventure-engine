#!/usr/bin/env python3
"""Isolation: the shared tools/playthrough/audio_facts.py for this scenario.   python3 scenarios/isolation/scripts/playthrough/audio_facts.py <out.md>"""
import os, runpy, sys
sys.argv = [sys.argv[0], 'isolation', *sys.argv[1:]]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools/playthrough/audio_facts.py'), run_name='__main__')
