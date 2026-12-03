"""ER-48 master palette (v2). Single-char keys shared by claude-pxl (.px.js) and Pixelbolt (.fx.json).
Ramps are hue-shifted: shadows lean blue/purple, highlights lean yellow/cyan."""
PAL = {
 # outline / dungeon floor (cool blue-violet → grey-teal)
 "k":"#0d0b14","1":"#141522","2":"#1c1e2e","3":"#262a3d","4":"#343a52","5":"#4a536e","6":"#6b7591","7":"#9aa5ba",
 "W":"#ffffff","w":"#fff1c9",
 # fire (crimson-violet shadow → gold)
 "a":"#4a1424","b":"#a3242c","c":"#e8441c","d":"#ff8a2b","e":"#ffd23d",
 # water (indigo → ice)
 "f":"#121c4a","g":"#1c3f8f","h":"#2f74d6","i":"#47b4ff","j":"#a6ecff",
 # earth (plum-brown → sand)
 "l":"#2b1a1e","m":"#5a3426","n":"#8a5a33","o":"#c08a52","p":"#e8c483",
 # wind (deep teal → mint)
 "q":"#134a4f","r":"#23938a","s":"#5fe0c0","t":"#c6fff0",
 # obsidian
 "u":"#1f1520","v":"#3b2533",
 # mud / moss / slime
 "x":"#1e1d14","y":"#33301d","z":"#52492a","A":"#7a7036","B":"#a8b85a","C":"#d9e88a",
 # enemy arcane (purple → magenta)
 "D":"#3b1247","E":"#7a2a8c","G":"#c04cff","H":"#ff3ea5",
 # mage cloth (navy → periwinkle)
 "I":"#1d2258","J":"#2f3e9e","K":"#5468d8","L":"#8fa4ff",
 # skin
 "M":"#8a4a46","N":"#d98a6a","O":"#ffc9a0",
}
RGB = {k: tuple(int(v[i:i+2],16) for i in (1,3,5)) for k,v in PAL.items()}
