#!/usr/bin/env python3
"""Showcase screenshots: copy the picked 240x160 shots from the final-build QA runs to
work/showcase/NN_name.png at 3x nearest-neighbour (720x480). work/showcase/ is git-ignored
(ROM-derived). Sources (all on the same build, cold boot / fresh warps; final16 in docs/status.md):
  tour3/   tools/qa/tour_all.py work/qa/final16/tour3
  fNN/     tools/qa/storyshots.sh NN work/qa/final16/fNN 75 110
  sc/      progress.py title (+ wait 300) ;  rk/  progress.py mini (+ rk/then.txt)
usage: showcase.py [--src work/qa/final16] [--out work/showcase]"""
import argparse
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PICKS = [
    ('title', 'sc/title.png'),
    ('opening_dejiko', 'tour3/01_first_dialogue.png'),
    ('name_entry', 'tour3/02_name_entry_kai.png'),
    ('main_menu', 'tour3/06_play_games_menu.png'),
    ('card_phase_goal_banner', 'tour3/08_goal_banner.png'),
    ('store_business_day', 'f11/s1061.png'),
    ('card_explanation', 'tour3/23_card_window_helper.png'),
    ('manager_card_roulette', 'f11/s1053.png'),
    ('victory', 'tour3/12_victory.png'),
    ('todays_rating', 'tour3/16_shop_after_stage.png'),
    ('manager_ranking', 'tour3/27_manager_ranking.png'),
    ('stage_select', 'tour3/58_stage_select.png'),
    ('minigame_howto', 'rk/a4.png'),
    ('cg_album', 'tour3/53_album.png'),
    ('bgg_member_evil', 'f11/s1022.png'),
    ('fake_dejiko', 'f16/s1006.png'),
    ('dejiko_grr', 'f16/s1071.png'),
    ('piyoko_valentine', 'f21/s1019.png'),
    ('puchiko_valentine_cg', 'f21/s1012.png'),
    ('gema_rags_brocade', 'f26/s1023.png'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(ROOT, 'work', 'qa', 'final16'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'showcase'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for i, (name, src) in enumerate(PICKS, 1):
        im = Image.open(os.path.join(a.src, src)).convert('RGB')
        assert im.size == (240, 160), (src, im.size)
        dst = os.path.join(a.out, '%02d_%s.png' % (i, name))
        im.resize((720, 480), Image.NEAREST).save(dst)
        print(dst, '<-', src)


if __name__ == '__main__':
    main()
