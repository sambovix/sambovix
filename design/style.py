"""Fonts and colours shared by every figure of the profile README."""
from svgkit import Font

regular, strong = Font("BarlowSemiCondensed-400"), Font("BarlowSemiCondensed-600")
THEMES = {"light": dict(bg="#FFFFFF", ink="#1F2328", soft="#59636E", line="#8C959F", accent="#00663A", tile="#E4E8EC"),
          "dark": dict(bg="#0D1117", ink="#F0F6FC", soft="#9198A1", line="#6E7681", accent="#3DBE82", tile="#21262D")}
