"""Genera assets/yow.png (512 px) y assets/yow.ico (16–256 px).

Diseño: cuadrado redondeado con degradado índigo → violeta y una onda de voz blanca
cuyas barras centrales forman una «Y».
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
S = 1024  # se dibuja grande y se reduce


def degradado(w, h, c1, c2):
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x * 0.45 + y * 0.55) / (w * 0.45 + h * 0.55)
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)
    return img


def icono(tam_final: int) -> Image.Image:
    fondo = degradado(S, S, (67, 56, 202), (168, 85, 247))
    mascara = Image.new("L", (S, S), 0)
    margen = int(S * 0.04)
    ImageDraw.Draw(mascara).rounded_rectangle((margen, margen, S - margen, S - margen), radius=int(S * 0.23), fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(fondo, (0, 0), mascara)

    capa = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    blanco = (255, 255, 255, 255)
    cx, cy = S / 2, S / 2

    if tam_final <= 24:
        # a 16–24 px solo se leen 3 barras gruesas
        barras = [(-0.24, 0.30), (0.0, 0.56), (0.24, 0.30)]
        ancho = S * 0.15
    else:
        barras = [(-0.30, 0.18), (-0.15, 0.36), (0.0, 0.0), (0.15, 0.36), (0.30, 0.18)]
        ancho = S * 0.085

    for dx, alto in barras:
        if alto == 0:
            continue
        x = cx + dx * S
        h = alto * S
        d.rounded_rectangle((x - ancho / 2, cy - h / 2, x + ancho / 2, cy + h / 2), radius=ancho / 2, fill=blanco)

    if tam_final > 24:
        # la «Y» central: dos brazos y un tallo
        g = S * 0.075
        d.line([(cx - S * 0.075, cy - S * 0.24), (cx, cy - S * 0.04)], fill=blanco, width=int(g))
        d.line([(cx + S * 0.075, cy - S * 0.24), (cx, cy - S * 0.04)], fill=blanco, width=int(g))
        d.line([(cx, cy - S * 0.04), (cx, cy + S * 0.24)], fill=blanco, width=int(g))
        for p in [(cx - S * 0.075, cy - S * 0.24), (cx + S * 0.075, cy - S * 0.24), (cx, cy - S * 0.04), (cx, cy + S * 0.24)]:
            d.ellipse((p[0] - g / 2, p[1] - g / 2, p[0] + g / 2, p[1] + g / 2), fill=blanco)

    sombra = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sombra.paste((20, 10, 60, 90), (0, int(S * 0.012)), capa.split()[3])
    sombra = sombra.filter(ImageFilter.GaussianBlur(S * 0.012))
    img = Image.alpha_composite(img, sombra)
    img = Image.alpha_composite(img, capa)
    return img.resize((tam_final, tam_final), Image.LANCZOS)


def main():
    icono(512).save(AQUI / "yow.png")
    tams = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    imgs = [icono(t) for t in tams]
    imgs[-1].save(AQUI / "yow.ico", sizes=[(t, t) for t in tams], append_images=imgs[:-1])
    # vista previa de varios tamaños juntos
    prev = Image.new("RGBA", (16 + 24 + 32 + 48 + 64 + 128 + 256 + 8 * 20, 276), (245, 245, 247, 255))
    x = 10
    for t in [16, 24, 32, 48, 64, 128, 256]:
        prev.paste(icono(t), (x, 266 - t), icono(t))
        x += t + 20
    prev.save(AQUI / "vista_previa.png")
    print("ok")


if __name__ == "__main__":
    main()
