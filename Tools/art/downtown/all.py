"""Builds any buildings of team downtown: blender ... --python all.py -- [ids] [--views=front,street] [--nopic]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dt import main
import apts, condos, towers, civic
if __name__ == "__main__": main({**towers.TABLE, **civic.TABLE, **condos.TABLE, **apts.TABLE})
