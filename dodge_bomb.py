import math
import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {  # 押下キーと移動量の対応辞書
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRectまたは爆弾Rect
    戻り値：タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue，画面外ならFalse
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:  # 横方向判定
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:  # 縦方向判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を5秒間表示する関数
    引数：画面Surface
    戻り値：なし
    """
    black_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black_img, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    black_img.set_alpha(200)  # 半透明にして背景をうっすら残す
    font = pg.font.Font(None, 80)
    txt = font.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect()
    txt_rct.center = WIDTH // 2, HEIGHT // 2
    black_img.blit(txt, txt_rct)
    cry_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 0.9)
    for x in (txt_rct.left - 50, txt_rct.right + 50):  # 文字列の左右に泣きこうかとん
        cry_rct = cry_img.get_rect()
        cry_rct.center = x, HEIGHT // 2
        black_img.blit(cry_img, cry_rct)
    screen.blit(black_img, (0, 0))
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    大きさの異なる爆弾Surfaceのリストと加速度のリストを作る関数
    引数：なし
    戻り値：タプル（爆弾Surfaceのリスト，加速度のリスト）
    """
    bb_imgs = []
    for r in range(1, 11):  # 半径10～100の10段階
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量タプルと，その方向を向いたこうかとんSurfaceの辞書を作る関数
    引数：なし
    戻り値：辞書（キー：合計移動量タプル，値：回転したこうかとんSurface）
    """
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)  # 左向き
    kk_flip = pg.transform.flip(kk_img, True, False)  # 右向き
    return {
        (0, 0): kk_img,  # キー押下がない場合
        (+5, 0): kk_flip,  # 右
        (+5, -5): pg.transform.rotozoom(kk_flip, 45, 1.0),  # 右上
        (0, -5): pg.transform.rotozoom(kk_flip, 90, 1.0),  # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 1.0),  # 左上
        (-5, 0): kk_img,  # 左
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 1.0),  # 左下
        (0, +5): pg.transform.rotozoom(kk_flip, -90, 1.0),  # 下
        (+5, +5): pg.transform.rotozoom(kk_flip, -45, 1.0),  # 右下
    }


def calc_orientation(org: pg.Rect, dst: pg.Rect,
                     current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    orgからdstへ向かう方向ベクトルを計算する関数
    引数：org 爆弾Rect，dst こうかとんRect，current_xy 現在の速度ベクトル
    戻り値：ノルムが√50になるよう正規化した方向ベクトル
    ただし，距離が300未満なら慣性として現在の速度ベクトルを返す
    """
    diff_x = dst.centerx - org.centerx
    diff_y = dst.centery - org.centery
    norm = math.hypot(diff_x, diff_y)
    if norm < 300:  # 近すぎる場合はすぐゲームオーバーにならないよう慣性で進む
        return current_xy
    scale = math.sqrt(50) / norm
    return diff_x * scale, diff_y * scale


def draw_status(screen: pg.Surface, tmr: int, stage: int) -> None:
    """
    画面左上に生存時間と爆弾のレベルを表示する関数
    引数：screen 画面Surface，tmr 経過フレーム数，stage 爆弾の段階（0～9）
    戻り値：なし
    """
    font = pg.font.Font(None, 40)
    sec = tmr / 50  # 50fpsなのでフレーム数を秒に換算
    txt = font.render(f"Time: {sec:.1f}s  Level: {stage + 1}", True, (255, 255, 255))
    bg_rct = txt.get_rect().inflate(20, 10)  # 文字の周りに余白をとる
    bg_rct.topleft = 10, 10
    pg.draw.rect(screen, (0, 0, 0), bg_rct)  # 背景に埋もれないよう黒地を敷く
    screen.blit(txt, txt.get_rect(center=bg_rct.center))


def main() -> None:
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()
    bb_rct.center = random.randint(10, WIDTH - 10), random.randint(10, HEIGHT - 10)
    vx, vy = +5, +5  # 爆弾の横方向速度，縦方向速度
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return
        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾が衝突したら終了
            gameover(screen)
            return
        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, tpl in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += tpl[0]  # 横方向の移動量
                sum_mv[1] += tpl[1]  # 縦方向の移動量
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):  # 画面外なら更新前の位置に戻す
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        kk_img = kk_imgs[tuple(sum_mv)]  # 飛ぶ方向に応じた画像に切り替える
        screen.blit(kk_img, kk_rct)
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))  # こうかとんに近づく
        stage = min(tmr // 500, 9)  # 10秒ごとに段階が上がる
        bb_img = bb_imgs[stage]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height
        avx, avy = vx * bb_accs[stage], vy * bb_accs[stage]
        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出たら反転
            vx *= -1
        if not tate:  # 縦方向にはみ出たら反転
            vy *= -1
        bb_rct.clamp_ip(screen.get_rect())  # 拡大・加速で壁に埋まらないよう画面内に戻す
        screen.blit(bb_img, bb_rct)
        draw_status(screen, tmr, stage)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
