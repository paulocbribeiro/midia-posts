#!/usr/bin/env python3
"""Reels Toolmec L2 Agronegócios (padrão aprovado pelo Paulo em 20/12/2026).

Uso: python3 toolmec_reel.py spec.json saida.mp4
spec.json: {"equip":[6 números de 1 a 8],
            "tips":[{"nome":"GRADE DE DISCOS","linhas":["...","...","..."],"fala":"..."}, x3]}
Se "tips" faltar, usa o banco TIPS_PADRAO (dicas gerais, ligadas aos equipamentos mostrados).
Tudo que o vídeo precisa está em ./assets (voz: edge-tts pt-BR-AntonioNeural).
"""
import json, math, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")
W, H = 1080, 1920
GOLD = (222, 178, 92); WHITE = (255, 255, 255)
FONT = os.path.join(A, "Anton-Regular.ttf")

# número: (imagem, NOME NA TELA, frase na tela, fala, y da legenda)
EQUIP = {
 1: ("eq1.jpg", "ESGOTADEIRA BASTIANI", "Tira o excesso de água e protege a raiz", "Esgotadeira Bastiani. Tira o excesso de água e protege a raiz.", 1235),
 2: ("eq2.jpg", "SUPER ENTAIPADEIRA BASTIANI", "Faz as taipas e mantém a água onde precisa", "Super Entaipadeira Bastiani. Faz as taipas e mantém a água onde precisa.", 1400),
 3: ("eq3.jpg", "ENXADA ROTATIVA MEC-RUL", "Deixa o solo pronto pra plantar", "Enxada rotativa Mêc-Rúl. Deixa o solo pronto pra plantar.", 1405),
 4: ("eq4.jpg", "NIVELADORA BASTIANI", "Terreno parelho, água bem distribuída", "Niveladora Bastiani. Terreno parelho, água bem distribuída.", 1400),
 5: ("eq5.jpg", "GRADE DE DISCOS", "Incorpora a palha e desmancha os torrões", "Grade de discos. Incorpora a palha e desmancha os torrões.", 1400),
 6: ("eq6.jpg", "MULTISULCADORA BASTIANI", "Abre os sulcos pra água correr certo", "Multisulcadora Bastiani. Abre os sulcos pra água correr certo.", 1400),
 7: ("eq7.jpg", "ROÇADEIRA BASTIANI", "Deixa a área limpa e pronta pro trabalho", "Roçadeira Bastiani. Deixa a área limpa e pronta pro trabalho.", 1520),
 8: ("eq8.jpg", "CARRETA GRANELEIRA SÃO JOSÉ", "Leva os grãos do campo ao armazém", "Carreta graneleira São José Gran Speed. Leva os grãos do campo ao armazém.", 1400),
}
TIPS_PADRAO = {
 1: {"nome": "ESGOTADEIRA BASTIANI", "linhas": ["LAVE DEPOIS DO TRABALHO,", "ENGRASE AS ARTICULAÇÕES", "E PROTEJA CONTRA A FERRUGEM"],
     "fala": "Esgotadeira: lave depois do trabalho, engraxe as articulações e proteja contra a ferrugem."},
 2: {"nome": "SUPER ENTAIPADEIRA BASTIANI", "linhas": ["REMOVA A TERRA ACUMULADA", "ENGRASE OS PONTOS DE ARTICULAÇÃO", "E CONFIRA OS PARAFUSOS"],
     "fala": "Super Entaipadeira: remova a terra acumulada, engraxe as articulações e confira os parafusos."},
 3: {"nome": "ENXADA ROTATIVA MEC-RUL", "linhas": ["CONFIRA O DESGASTE DAS FACAS", "E O NÍVEL DE ÓLEO DA CAIXA", "ANTES DE CADA TRABALHO"],
     "fala": "Enxada rotativa: confira o desgaste das facas e o nível de óleo da caixa antes de cada trabalho."},
 4: {"nome": "NIVELADORA BASTIANI", "linhas": ["CONFIRA O DESGASTE DA LÂMINA", "O APERTO DOS PARAFUSOS", "E ENGRASE AS ARTICULAÇÕES"],
     "fala": "Niveladora: confira o desgaste da lâmina, o aperto dos parafusos e engraxe as articulações."},
 5: {"nome": "GRADE DE DISCOS", "linhas": ["LIMPE OS DISCOS DEPOIS DO USO", "E ENGRASE OS ROLAMENTOS", "PRA PROLONGAR A VIDA ÚTIL"],
     "fala": "Grade de discos: limpe os discos e engraxe os rolamentos pra durar mais."},
 6: {"nome": "MULTISULCADORA BASTIANI", "linhas": ["CONFIRA O DESGASTE DAS PONTAS", "E O APERTO DOS PARAFUSOS", "ANTES DE CADA SAFRA"],
     "fala": "Multisulcadora: confira o desgaste das pontas e o aperto dos parafusos antes de cada safra."},
 7: {"nome": "ROÇADEIRA BASTIANI", "linhas": ["CONFIRA O ESTADO DAS FACAS", "ENGRASE O EIXO E O CARDAN", "ANTES DE CADA USO"],
     "fala": "Roçadeira: confira o estado das facas e engraxe o eixo e o cardã antes de cada uso."},
 8: {"nome": "CARRETA GRANELEIRA SÃO JOSÉ", "linhas": ["CALIBRE OS PNEUS", "ENGRASE OS PONTOS DE LUBRIFICAÇÃO", "E CONFIRA OS FREIOS"],
     "fala": "Carreta graneleira: calibre os pneus, engraxe os pontos de lubrificação e confira os freios."},
}
# fundos de campo (arquivo, início em s) — intro, 3 dicas, final
BG_INTRO = ("campo7.mp4", 8); BG_TIPS = [("campo3.mp4", 4), ("campo8.mp4", 6), ("campo6.mp4", 10)]; BG_OUTRO = ("campo5.mp4", 3)
MUSICA_INICIO = 3


def font(s): return ImageFont.truetype(FONT, s)
def run(a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + a, check=True)
def dur_of(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))


def fit916(p):
    im = Image.open(p).convert("RGB")
    if im.size == (W, H): return im
    bg = Image.eval(im.resize((W, H)).filter(ImageFilter.GaussianBlur(40)), lambda v: int(v * 0.55))
    h = int(im.height * W / im.width)
    bg.paste(im.resize((W, h)), (0, (H - h) // 2)); return bg


def caption(im, name, phrase, y):
    d = ImageDraw.Draw(im, "RGBA")
    for t, sz, col in ((name, 84, (255, 205, 70)), (phrase, 50, WHITE)):
        f = font(sz)
        while d.textlength(t, font=f) > 1000: sz -= 2; f = font(sz)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0)); y += sz + 34
    return im


def tracked(d, text, y, size, track, fill, stroke=0):
    f = font(size)
    while sum(d.textlength(c, font=f) for c in text) + track * (len(text) - 1) > 1000 and size > 24:
        size -= 2; f = font(size)
    ws = [d.textlength(c, font=f) for c in text]; x = (W - sum(ws) - track * (len(text) - 1)) / 2
    for c, w in zip(text, ws):
        d.text((x, y), c, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0)); x += w + track


def base(dark=125): return Image.new("RGBA", (W, H), (0, 0, 0, dark))
def logo(im, y, lw=620):
    lg = Image.open(os.path.join(A, "logo_transp.png")).convert("RGBA"); lh = int(lg.height * lw / lg.width)
    im.alpha_composite(lg.resize((lw, lh)), ((W - lw) // 2, y))


def ov_intro():
    im = base(); logo(im, 420); d = ImageDraw.Draw(im)
    tracked(d, "MÁQUINAS PARA O SEU CAMPO", 830, 72, 5, WHITE, 5); d.line((340, 960, 740, 960), fill=GOLD + (255,), width=3)
    tracked(d, "CONHEÇA O QUE A TOOLMEC L2", 1030, 46, 6, GOLD, 3); tracked(d, "AGRONEGÓCIOS PODE OFERECER", 1100, 46, 6, GOLD, 3); return im


def ov_tip(nome, linhas):
    im = base(); d = ImageDraw.Draw(im)
    tracked(d, "DICA TÉCNICA", 560, 96, 6, GOLD, 5); tracked(d, "TOOLMEC L2 AGRONEGÓCIOS", 700, 40, 7, WHITE, 3)
    d.line((340, 790, 740, 790), fill=GOLD + (255,), width=3); tracked(d, nome.upper(), 880, 74, 5, WHITE, 5)
    y = 1030
    for l in linhas[:3]: tracked(d, l.upper(), y, 48, 3, (235, 235, 235), 4); y += 78
    return im


def ov_outro():
    a = base(150); logo(a, 380, 700); d = ImageDraw.Draw(a)
    tracked(d, "TOOLMEC L2 AGRONEGÓCIOS", 820, 60, 9, WHITE, 4); d.line((340, 960, 740, 960), fill=GOLD + (255,), width=3)
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    tracked(d, "FAÇA PARTE DESTA JORNADA", 1050, 54, 12, GOLD, 4)
    for k, t in enumerate(["www.toolmec.com.br", "www.paulocbribeiro.com.br"]): tracked(d, t, 1290 + k * 70, 40, 5, WHITE, 3)
    tracked(d, "AV. IMPERADOR DOM PEDRO I, 1701, GALPÃO 3", 1480, 30, 3, (230, 230, 230), 2)
    tracked(d, "PELOTAS/RS (ENTRADA PELA BR-392)", 1530, 30, 3, (230, 230, 230), 2); return a, b


def tts(text, rate, out):
    env = dict(os.environ)
    ca = os.path.expanduser("~/.ccr/ca-bundle.crt")
    if os.path.exists(ca): env.setdefault("SSL_CERT_FILE", ca)
    cmd = ["edge-tts", "--voice", "pt-BR-AntonioNeural", "--rate=" + rate, "--text", text, "--write-media", out]
    if os.environ.get("HTTPS_PROXY"): cmd[1:1] = ["--proxy", os.environ["HTTPS_PROXY"]]
    subprocess.run(cmd, check=True, env=env, capture_output=True)
    return dur_of(out)


def card_seg(out, bg, dur, ovs, fadeB=None):
    clip, ss = bg
    a = ["-ss", str(ss), "-stream_loop", "-1", "-i", os.path.join(A, clip)]
    for p in ovs: a += ["-loop", "1", "-framerate", "30", "-t", str(dur), "-i", p]
    fl = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=6,eq=brightness=-0.10:saturation=1.1,setsar=1,fps=30[b];[b][1:v]overlay[o1]"
    last = "o1"
    if len(ovs) == 2:
        fl += f";[2:v]format=rgba,fade=t=in:st={fadeB}:d=1.0:alpha=1[ob];[o1][ob]overlay[o2]"; last = "o2"
    fl += f";[{last}]format=yuv420p,fade=t=in:st=0:d=0.6,fade=t=out:st={dur - 0.6}:d=0.6[v]"
    run(a + ["-filter_complex", fl, "-map", "[v]", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out])


def photo_seg(out, jpg, dur):
    run(["-loop", "1", "-framerate", "30", "-t", str(dur), "-i", jpg, "-vf", f"scale=1080:1920,format=yuv420p,fade=t=in:st=0:d=0.5,fade=t=out:st={dur - 0.5}:d=0.5,setsar=1",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out])


def main(spec_path, saida):
    spec = json.load(open(spec_path, encoding="utf-8"))
    ids = [int(x) for x in spec["equip"]]; assert len(ids) == 6 and all(i in EQUIP for i in ids)
    tips = spec.get("tips") or [TIPS_PADRAO[i] for i in ids[-3:]]
    assert len(tips) == 3
    tmp = tempfile.mkdtemp(prefix="toolmec_")
    T = lambda n: os.path.join(tmp, n)

    # 1) falas (a duração de cada bloco acompanha a fala)
    falas = [("Quer produzir mais? Conheça as máquinas que a Tôlmék éle dois Agronegócios pode oferecer.", 0.4)]
    falas += [(EQUIP[i][3], 0.4) for i in ids]
    for k, t in enumerate(tips):
        falas.append((("Dica técnica Tôlmék éle dois. " if k == 0 else "") + t["fala"], 0.4))
    durs = []; chosen = []
    for k, (txt, off) in enumerate(falas):
        rate = "+10%"; d = tts(txt, rate, T(f"f{k}.mp3"))
        if d > 7.4:  # fala longa: acelera um pouco
            for rate in ("+20%", "+30%"):
                d = tts(txt, rate, T(f"f{k}.mp3"))
                if d <= 7.4: break
        durs.append(max(7, math.ceil(d + off + 0.7))); chosen.append(d)
        print("fala", k, rate, round(d, 2), "->", durs[-1], "s")
    D = durs + [10]  # intro, 6 equipamentos, 3 dicas, final
    starts = [0]
    for x in D: starts.append(starts[-1] + x)
    TOT = starts[-1]; o = starts[-2]
    print("total", TOT, "s; final em", o)

    # 2) vídeo
    card_seg(T("h0.mp4"), BG_INTRO, D[0], [_save(ov_intro(), T("ov0.png"))])
    for n, i in enumerate(ids, 1):
        img, nome, frase, _, y = EQUIP[i]
        caption(fit916(os.path.join(A, img)), nome, frase, y).save(T(f"s{n}.jpg"), quality=92)
        photo_seg(T(f"h{n}.mp4"), T(f"s{n}.jpg"), D[n])
    for k, t in enumerate(tips):
        card_seg(T(f"h{7 + k}.mp4"), BG_TIPS[k], D[7 + k], [_save(ov_tip(t["nome"], t["linhas"]), T(f"ovt{k}.png"))])
    a, b = ov_outro()
    card_seg(T("h10.mp4"), BG_OUTRO, D[10], [_save(a, T("ova.png")), _save(b, T("ovb.png"))], fadeB=3.6)
    open(T("cat.txt"), "w").write("".join(f"file '{T(f'h{i}.mp4')}'\n" for i in range(11)))
    run(["-f", "concat", "-safe", "0", "-i", T("cat.txt"), "-c", "copy", T("video.mp4")])

    # 3) narração (blocos + fechamento espaçado e elegante)
    items = [(k, starts[k] + off, T(f"f{k}.mp3")) for k, (_, off) in enumerate(falas)]
    outs = [(1.0, "Tôlmék éle dois Agronegócios."), (4.4, "Faça parte desta jornada.")]
    for j, (off, t) in enumerate(outs):
        tts(t, "-8%", T(f"o{j}.mp3")); items.append((100 + j, o + off, T(f"o{j}.mp3")))
    inp = []; fl = []; lab = ""
    for n, (_, t0, f) in enumerate(items):
        ms = int(t0 * 1000); inp += ["-i", f]
        fl.append(f"[{n}:a]adelay={ms}|{ms},aresample=44100[a{n}]"); lab += f"[a{n}]"
    fc = ";".join(fl) + f";{lab}amix=inputs={len(items)}:normalize=0,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=2[nr]"
    run(inp + ["-filter_complex", fc, "-map", "[nr]", T("narr.wav")])

    # 4) música aprovada (rock motivacional), abaixa sob a voz e no final
    run(["-i", T("narr.wav"), "-i", os.path.join(A, "musica.mp3"), "-filter_complex",
         f"[0:a]apad=whole_dur={TOT},aformat=channel_layouts=stereo,asplit=2[n1][n2];"
         f"[1:a]atrim={MUSICA_INICIO}:{MUSICA_INICIO + TOT + 2},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.8,"
         f"volume='if(lt(t,{o - 2}),0.75,max(0.22,0.75-0.53*(t-{o - 2})/2))':eval=frame,lowpass=f=3200:enable='gte(t,{o - 1})',"
         f"afade=t=out:st={TOT - 5}:d=5,atrim=0:{TOT}[m];[m][n1]sidechaincompress=threshold=0.025:ratio=6:attack=20:release=450[md];"
         f"[n2][md]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=9[a]", "-map", "[a]", T("audio.wav")])
    run(["-i", T("video.mp4"), "-i", T("audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida])
    print("pronto:", saida, round(dur_of(saida), 1), "s")


def _save(im, p): im.save(p); return p


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
