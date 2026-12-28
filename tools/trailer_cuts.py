"""Which seconds of which recordings make the screenshots, the GIF and the trailer of each game (see tools/trailer.py)"""
W, GOLD, SOFT = (255, 255, 255), (255, 214, 120), (232, 226, 238)
M = 'work/media/'


def first(title, sub, line='Complete English translation'): return ('card', 4, [('SEGA DREAMCAST', 40, SOFT), (title, 130, W)] + ([(sub, 64, GOLD)] if sub else []) + [(line, 46, SOFT)])
def last(slug, what): return ('card', 6, [('English patch v1.0', 100, W), (what, 44, SOFT), ('github.com/second-save/' + slug, 50, GOLD), ('Free fan translation. You need your own Japanese disc.', 36, SOFT)])


ALL = 'Story, menus, film subtitles, lettering and staff roll'
G = {
 'sw1': dict(slug='sakura-wars-1-en', back=(58, 18, 40), edge=(222, 120, 160), song=(M + 'sw1_MOVIE000.wav', 0), film=('sw1_op', 0),
   trailer=[first('Sakura Wars', ''), ('song', 32), ('sw1_a', 2, 5), ('sw1_a', 10, 5), ('sw1_f', 5, 4), ('sw1_f', 22, 5), ('sw1_f', 46, 6), ('sw1_MOVIE002', 10, 5), ('sw1_c', 9, 4), ('sw1_d', 21, 4), ('sw1_e', 14, 3), ('sw1_e', 30, 4), last('sakura-wars-1-en', ALL)],
   shots=[('episode', 'sw1_a', 5), ('black-nest', 'sw1_a', 14), ('dialogue', 'sw1_a', 54), ('rescue', 'sw1_f', 25), ('duel', 'sw1_f', 48), ('film', 'sw1_MOVIE002', 12.5), ('cooking', 'sw1_d', 25), ('koi-koi', 'sw1_e', 9), ('save', 'sw1_b', 5)],
   gif=[('sw1_a', 4, 2), ('sw1_f', 22.5, 3.5), ('sw1_f', 46, 3), ('sw1_d', 22, 2)]),
 'sw3': dict(slug='sakura-wars-3-en', back=(20, 28, 62), edge=(178, 146, 84), song=(M + 'sw3_OP1.wav', 0), film=('sw3_OP1', 0),
   trailer=[first('Sakura Wars 3', 'Is Paris Burning?'), ('song', 26), ('sw3_a', 24, 4), ('sw3_a', 30, 4), ('sw3_a', 46, 4), ('sw3_H106', 5, 4), ('sw3_b', 32, 4), ('sw3_b', 45, 6), ('sw3_b', 63, 5), ('sw3_b', 84, 8), ('sw3_b', 100, 5), ('sw3_c', 41, 5), ('sw3_H115', 58, 5), last('sakura-wars-3-en', ALL)],
   shots=[('theater', 'sw3_a', 26.5), ('blue-eye', 'sw3_a', 47), ('lord-laurence', 'sw3_a', 79), ('inspector', 'sw3_b', 34), ('ciseaux', 'sw3_b', 73), ('paris-combat-revue', 'sw3_b', 104), ('film', 'sw3_H106', 49), ('minigame', 'sw3_c', 42.5), ('menu', 'sw3_c', 13)],
   gif=[('sw3_a', 25, 2.5), ('sw3_b', 71, 3), ('sw3_b', 102, 3)]),
 'sw4': dict(slug='sakura-wars-4-en', back=(34, 24, 58), edge=(196, 120, 150), song=(M + 'sw4_OP2.wav', 0), film=('sw4_OP2', 0),
   trailer=[first('Sakura Wars 4', 'Fall in Love, Maiden'), ('song', 24), ('sw4_a', 48, 4), ('sw4_a', 66, 4), ('sw4_M1', 18, 6), ('sw4_d', 46, 4), ('sw4_d', 62, 3), ('sw4_d', 74, 6), ('sw4_d', 85, 5), ('sw4_M2', 36, 6), last('sakura-wars-4-en', ALL)],
   shots=[('title', 'sw4_t', 6), ('menu', 'sw4_t', 2), ('poem', 'sw4_a', 58), ('system-file', 'sw4_a', 16)],
   gif=[]),
 'og': dict(slug='struggles-of-ichiro-ogami-en', back=(52, 16, 30), edge=(206, 70, 84), song=(M + 'og_M0101.wav', 60), film=('og_M0101', 0),
   trailer=[first('The Struggles of Ichiro Ogami', ''), ('song', 84), ('og_a', 36, 5), ('og_a', 80, 4), ('og_a', 86, 5), ('og_M0106', 57, 6), ('og_b', 23, 4), ('og_f', 47, 4), ('og_d', 11, 3), ('og_d', 24, 5), ('og_M0104', 13, 6), last('struggles-of-ichiro-ogami-en', 'Script, minigames, extras and the filmed stage show')],
   shots=[('title', 'og_a', 0.5), ('plans', 'og_a', 6.5), ('lots', 'og_a', 38.5), ('star', 'og_a', 99.5), ('stage-song', 'og_M0101', 80), ('stage-show', 'og_M0106', 60), ('script-reader', 'og_s', 13), ('flyers', 'og_f', 50), ('card-wars', 'og_d', 25)],
   gif=[('og_a', 80, 3), ('og_a', 97, 3), ('og_d', 23.5, 3)]),
 'on': dict(slug='sakura-wars-online-en', back=(24, 40, 70), edge=(120, 170, 210), song=(M + 'on_3510.wav', 0), film=('ont_g0', 0),
   trailer=[first('Sakura Wars Online', 'Imperial Capital & Paris', 'Both games in English'), ('ont_t', 1, 5), ('ont_g0', 9, 4), ('ont_g0', 26, 5), ('ont_g0', 58, 5), ('ont_g1', 47, 7), ('onp_t', 1, 5), ('ont_g2', 14, 7), ('ont_g3', 26, 6), ('ont_g3', 42, 5), last('sakura-wars-online-en', 'Offline card games and mahjong playable without a server')],
   shots=[('imperial-capital', 'ont_t', 3), ('paris', 'onp_t', 5), ('games', 'ont_g0', 1), ('koi-koi', 'ont_g0', 60.5), ('pair-koi-koi', 'ont_g1', 50), ('rules', 'ont_g2', 12.5), ('daifugo', 'ont_g2', 28), ('poker', 'ont_g3', 44.5), ('poker-call', 'ont_g3', 56)],
   gif=[('ont_g0', 0, 1.5), ('ont_g1', 49, 3), ('ont_g3', 43, 4)]),
}
