"""What each shown moment really was, judged by eye from picture strips with the guess hidden (2026-12-24).
K = kill attempt by your side, B = block by your side, X = neither (set, their hit, loose ball), ? = can't tell. Order = kb_cache.py's order."""
L={'1':'KKKXBK KKKBKK KKKKBK KKKBK','2':'KKKKBK KKKKKX BKBBKX KKXBKK XKBBKK KKK','3':'KKBKKK XBBBBK KKKBKB ?BXXKB K','4':'KBKKXB BKXXKB BKBKX? KKKBXK KKKBXB K',
'5':'XKBKKK KKBXKB BKBXKX XKKKBB KBBX?X KBKBKK XXKKXK BXBBBX ??K','6':'KKKXKX KKKXXX KKBKKB BXKKKK KBKKKX BKBXK','7':'BBKKBB XK?BKK BKBKXB BXKBKX KXKKBK K?'}
L={g:v.replace(' ','') for g,v in L.items()}
# 35 more, from moments the page hides because the player guess is weak (order = kb_fresh.py's)
M={'1':'KKXBK','2':'KXBKK','3':'KBKKB','4':'XBKKX','5':'KKXKK','6':'XKKXK','7':'XXBXX'}
