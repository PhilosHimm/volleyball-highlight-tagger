"""Point endings marked by eye, in seconds from the clip's first automatic end: (last attack, point over).
MORE: play went on into the next clip. DEAD: the point was over long before. Unsure ones are left out."""
END={1:dict(r42=(-4.2,-3.5),r22=(-4.2,-3.3),r12=(-3.6,-2.7),r51=(-4.3,-3.3)),
 2:dict(r10=(.1,1.2),r62=(-2.9,-2.1),r69=(-4.2,-3.6)),
 3:dict(r28=(-4.1,-3.5),r74=(2.4,3.3),r83=(-4.1,-3.0)),
 4:dict(r13=(-3.5,-2.7),r57=(-2.8,-1.9),r63=(-2.8,-2.2),r75=(-2.8,-1.6)),
 5:dict(r139=(1.5,2.3),r40=(-3.1,-2.3),r84=(0,.9),r86=(-4.3,-3.5)),
 6:dict(r11=(-8.4,-7.3),r116=(3.0,3.9),r27=(-3.5,-2.8),r47=(-3.2,-2.4)),
 7:dict(r26=(-4.2,-3.5),r69=(-4.7,-3.0),r75=(-3.6,-2.8),r86=(-3.6,-2.6))}
MORE={1:['r82'],2:['r58'],6:['r52']};DEAD={2:['r55'],3:['r18']}
# Marked blind after the finder was built: used once as the final test. Point over only.
FRESH={1:dict(r14=-3.1,r31=.5,r19=-2.8,r79=-2.3),2:dict(r48=-2.2,r57=-7.0,r38=-1.7,r24=-2.2),3:dict(r58=-1.9,r71=-4.0,r37=-2.3,r24=-2.6),
 4:dict(r45=-2.0,r11=-1.6,r71=-1.5),5:dict(r125=-.4,r103=-2.5,r105=-1.7),6:dict(r70=-5.5,r48=-4.1,r87=-2.2),7:dict(r12=-4.0,r43=-1.5,r71=-1.9,r51=1.1)}
