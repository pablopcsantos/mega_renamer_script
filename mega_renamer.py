#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# MEGA Renamer
# Utilitário desenvolvido de forma independente por Pablo Phillipe Cândido dos Santos
# para renomear arquivos em lote no MEGA por meio do MEGAcmd.
# Independently developed by Pablo Phillipe Cândido dos Santos to batch rename
# files in MEGA through MEGAcmd.
# A IA generativa foi usada como apoio. A concepção, implementação, integração
# e verificação do projeto são de responsabilidade do autor.
# Generative AI assisted development. The author is responsible for the
# project's design, implementation, integration and verification.
# Desarrollado de forma independiente por Pablo Phillipe Cândido dos Santos
# para renombrar archivos por lotes en MEGA mediante MEGAcmd. La IA generativa
# sirvió de apoyo. El autor es responsable de la concepción, implementación,
# integración y verificación del proyecto.
# Currículo Lattes: http://lattes.cnpq.br/9500873674712528
"""
mega_renamer.py - Renomeia arquivos em lote no MEGA usando o MEGAcmd.

Funcionalidades:
  --delete-chars POS QTD  apaga QTD caracteres a partir da posição POS
                          (1 = primeiro caractere; -1 = último, antes da
                          extensão). Repetível.
  --replace DE PARA       substitui o texto DE por PARA (repetível)
  --remove-segment X      remove um trecho qualquer do nome (repetível)
  --remove-prefix X       remove prefixo (se existir)
  --remove-suffix X       remove sufixo (antes da extensão, se existir)
  --add-prefix X          adiciona prefixo (ignora se o nome já começa com X)
  --add-suffix X          adiciona sufixo ANTES da extensão (ignora se já termina com X)
  --exclude-prefix X      ignora arquivos que começam com X (repetível)
  --exclude-suffix X      ignora arquivos que terminam com X antes da extensão (repetível)
  --regex                 trata --replace e --remove-segment como expressão regular
  --on-conflict skip|number  o que fazer se o novo nome já existir:
                          skip (padrão) não renomeia; number usa 'nome (1).ext'

Nomes iguais: o script nunca sobrescreve um arquivo. Nomes que diferem só
em maiúsculas/minúsculas contam como iguais (o Windows não aceita os dois).
Se o dono de um nome também vai ser renomeado, a ordem é ajustada para que
ele saia primeiro.

Todas as operações agem só no nome, nunca na extensão (.jpg, .mp4...).

Filtro por tamanho do título (contado sem a extensão, antes de alterar):
  --longer-than N         só processa títulos com MAIS de N caracteres
  --shorter-than N        só processa títulos com MENOS de N caracteres
  Os dois podem ser usados juntos para definir uma faixa.

Filtros --exclude-prefix e --exclude-suffix usam o nome ORIGINAL, antes de
qualquer alteração, sem a extensão; se qualquer filtro combinar, o arquivo
inteiro é ignorado, mesmo com várias operações no mesmo comando.

Ordem de aplicação: delete-chars -> replace -> remove-segment
                    -> remove-prefix -> remove-suffix -> add-prefix -> add-suffix

Pré-requisitos:
  1. MEGAcmd instalado (https://mega.io/cmd) e com os comandos mega-* no PATH
  2. Sessão iniciada pelo MEGAcmdShell (comando: login seu@email.com)
     ou com:  mega-login seu@email.com 'SUA_SENHA'

Exemplos:
  python mega_renamer.py /Fotos --add-prefix futebol_ --dry-run
  python mega_renamer.py /Fotos --add-prefix futebol_ --filter "*.jpg"
  python mega_renamer.py /Fotos --remove-prefix IMG_ --add-suffix _2026
  python mega_renamer.py /Fotos --add-suffix _2026 --exclude-suffix _2025 --exclude-suffix _final --dry-run
  python mega_renamer.py /Fotos --add-prefix novo_ --exclude-prefix IMG_ --exclude-prefix antigo_ --dry-run
  python mega_renamer.py /Fotos --remove-segment " (1)" --remove-segment "copia"
  python mega_renamer.py /Fotos --replace "_" " " --replace "jogo" "partida"
  python mega_renamer.py /Fotos --delete-chars 1 4      (apaga os 4 primeiros)
  python mega_renamer.py /Fotos --delete-chars -3 3     (apaga os 3 últimos)
  python mega_renamer.py /Fotos --count                 (conta só esta pasta)
  python mega_renamer.py /Fotos --count -r              (inclui subpastas)
  python mega_renamer.py /Fotos --longer-than 15 --delete-chars -5 5
                                       (só títulos com mais de 15 caracteres)
  python mega_renamer.py /Fotos --recursive --add-prefix futebol_ --yes
"""

import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

# Linha de "mega-ls -l":  FLAGS  VERS  SIZE  DATA  NOME
LS_REGEX = re.compile(
    r"^(\S{4})\s+(\S+)\s+(\S+)\s+\d{2}\w{3}\d{4}\s+\d{2}:\d{2}:\d{2}\s+(.*)$"
)


# --------------------------------------------------------------------------
# Comunicação com o MEGAcmd
# --------------------------------------------------------------------------
def mega(cmd, *args):
    """Executa um comando mega-* e retorna (código, stdout, stderr)."""
    exe = shutil.which(f"mega-{cmd}")
    if exe is None:
        sys.exit(
            f"ERRO: 'mega-{cmd}' não encontrado. Instale o MEGAcmd e "
            "adicione-o ao PATH."
        )
    proc = subprocess.run(
        [exe, *args], capture_output=True, text=True, encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


def check_login():
    code, out, _ = mega("whoami")
    if code != 0 or "Not logged in" in out:
        sys.exit(
            "ERRO: você não está logado. Entre pelo MEGAcmdShell "
            "(comando: login seu@email.com) ou rode: "
            "mega-login seu@email.com 'SUA_SENHA'"
        )


def list_dir(remote_dir):
    """Retorna lista de (nome, é_pasta) do diretório remoto."""
    code, out, err = mega("ls", "-l", remote_dir)
    if code != 0:
        sys.exit(f"ERRO ao listar '{remote_dir}': {(err or out).strip()}")
    items = []
    for line in out.splitlines():
        m = LS_REGEX.match(line.rstrip())
        if m:
            flags, name = m.group(1), m.group(4)
            items.append((name, flags.startswith("d")))
    return items


def join_remote(base, name):
    return base.rstrip("/") + "/" + name


# --------------------------------------------------------------------------
# Lógica de transformação do nome
# --------------------------------------------------------------------------
def starts(text, prefix, ignore_case):
    return text.lower().startswith(prefix.lower()) if ignore_case else text.startswith(prefix)


def ends(text, suffix, ignore_case):
    return text.lower().endswith(suffix.lower()) if ignore_case else text.endswith(suffix)


def delete_chars(stem, ranges):
    """Apaga caracteres por posição, todas contadas no nome ORIGINAL.

    ranges: lista de (pos, qtd).
      pos >= 1 conta do início (1 = primeiro caractere).
      pos <= -1 conta do fim (-1 = último caractere).
      A exclusão segue para a direita a partir de pos.
    Retorna (novo_stem, [notas]).
    """
    n = len(stem)
    drop, notes = set(), []
    for pos, qtd in ranges:
        start = pos - 1 if pos > 0 else n + pos
        if start < 0 or start >= n:
            notes.append(f"posição {pos} fora do nome ({n} caracteres)")
            continue
        drop.update(range(start, min(start + qtd, n)))
    return "".join(c for i, c in enumerate(stem) if i not in drop), notes


def transform(name, is_dir, a):
    """Retorna (novo_nome, [notas])."""
    stem, ext = (name, "") if is_dir else os.path.splitext(name)
    notes = []
    flags = re.IGNORECASE if a.ignore_case else 0

    # 1) apagar caracteres por posição (posições contadas no nome original)
    if a.delete_chars:
        stem, dnotes = delete_chars(stem, a.delete_chars)
        notes += dnotes

    # 2) substituir textos
    for old, new in a.replace or []:
        if a.regex:
            stem = re.sub(old, new, stem, flags=flags)
        else:
            # lambda evita que barras invertidas em NEW sejam interpretadas
            stem = re.sub(re.escape(old), lambda _m, s=new: s, stem, flags=flags)

    # 3) remover segmentos
    for seg in a.remove_segment or []:
        if a.regex:
            stem = re.sub(seg, "", stem, flags=flags)
        else:
            stem = re.sub(re.escape(seg), "", stem, flags=flags)

    # 4) remover prefixo
    if a.remove_prefix and starts(stem, a.remove_prefix, a.ignore_case):
        stem = stem[len(a.remove_prefix):]

    # 5) remover sufixo
    if a.remove_suffix and ends(stem, a.remove_suffix, a.ignore_case):
        stem = stem[: len(stem) - len(a.remove_suffix)]

    # 6) adicionar prefixo (ignora se já existe)
    if a.add_prefix:
        if starts(stem, a.add_prefix, a.ignore_case):
            notes.append(f"já possui prefixo '{a.add_prefix}'")
        else:
            stem = a.add_prefix + stem

    # 7) adicionar sufixo (ignora se já existe)
    if a.add_suffix:
        if ends(stem, a.add_suffix, a.ignore_case):
            notes.append(f"já possui sufixo '{a.add_suffix}'")
        else:
            stem = stem + a.add_suffix

    return stem + ext, notes


# --------------------------------------------------------------------------
# Filtros por prefixo e sufixo do nome original
# --------------------------------------------------------------------------
def excluded_affix(name, is_dir, a):
    """Motivo de exclusão, ou None. Verifica o nome ORIGINAL, sem extensão."""
    stem = name if is_dir else os.path.splitext(name)[0]
    for prefix in a.exclude_prefix or []:
        if starts(stem, prefix, a.ignore_case):
            return f"prefixo excluído '{prefix}'"
    for suffix in a.exclude_suffix or []:
        if ends(stem, suffix, a.ignore_case):
            return f"sufixo excluído '{suffix}'"
    return None


# --------------------------------------------------------------------------
# Planejamento e execução
# --------------------------------------------------------------------------
def title_length(name, is_dir):
    """Quantidade de caracteres do título (sem a extensão; pasta = nome todo)."""
    return len(name if is_dir else os.path.splitext(name)[0])


# conteúdo de cada pasta no momento da listagem (para detectar mudanças)
SNAPSHOT = {}


def name_key(name):
    """Chave de comparação de nomes: ignora maiúsculas/minúsculas.

    O MEGA aceita 'Foto.jpg' e 'foto.jpg' na mesma pasta, mas o Windows não.
    Comparar sem diferenciar evita conflitos ao sincronizar com o computador.
    """
    return name.casefold()


def numbered_name(new, is_dir, taken):
    """Primeiro nome livre no formato 'nome (1).ext', 'nome (2).ext'..."""
    stem, ext = (new, "") if is_dir else os.path.splitext(new)
    k = 1
    while True:
        cand = f"{stem} ({k}){ext}"
        if taken[name_key(cand)] == 0:
            return cand
        k += 1


def resolve_conflicts(remote_dir, items, wishes, a):
    """Decide quais renomeações são seguras e em que ordem executá-las.

    items:  todos os (nome, é_pasta) da pasta, como estão hoje no MEGA.
    wishes: lista de (nome_antigo, é_pasta, nome_novo, notas) desejados.

    Regras:
      - um destino só é aceito se nenhum item da pasta tiver esse nome
        (sem diferenciar maiúsculas) no momento em que a renomeação rodar;
      - se o dono do nome também vai ser renomeado, ele roda antes
        (ex.: B -> C antes de A -> B);
      - o que sobrar é conflito: ignorado ou numerado, conforme --on-conflict.
    Retorna (aceitos_em_ordem, ignorados).
    """
    taken = Counter(name_key(n) for n, _ in items)
    current = [n for n, _ in items]          # nomes reais, para as mensagens
    pending = list(wishes)
    accepted, skipped = [], []
    cancelled = set()                        # chaves de quem ficou parado

    def owner(new):
        k = name_key(new)
        return next((n for n in current if name_key(n) == k), new)

    def free_for(old, new):
        k = name_key(new)
        # mudar só maiúsculas/minúsculas do próprio nome é permitido
        return taken[k] == 0 or (k == name_key(old) and taken[k] == 1)

    def accept(old, new, notes):
        taken[name_key(old)] -= 1
        taken[name_key(new)] += 1
        current.remove(old)
        current.append(new)
        accepted.append((remote_dir, old, new, notes))

    while pending:
        progress = True
        while progress:
            progress = False
            rest = []
            for old, is_dir, new, notes in pending:
                if free_for(old, new):
                    accept(old, new, notes)
                    progress = True
                else:
                    rest.append((old, is_dir, new, notes))
            pending = rest
        if not pending:
            break

        old, is_dir, new, notes = pending.pop(0)
        if a.on_conflict == "number":
            alt = numbered_name(new, is_dir, taken)
            accept(old, alt, notes + [f"'{new}' já existia; numerado"])
        else:
            k = name_key(new)
            busy = owner(new)
            if k in {name_key(o) for o, *_ in pending}:
                why = (f"'{busy}' é o nome atual de outro arquivo que também "
                       "seria renomeado (troca circular)")
            elif k in cancelled:
                why = (f"'{busy}' continua ocupado, porque a renomeação "
                       "desse arquivo também foi cancelada")
            elif busy != new:
                why = (f"'{busy}' já existe na pasta (só muda maiúscula/"
                       "minúscula, e o Windows trata como o mesmo nome)")
            else:
                why = f"'{new}' já existe na pasta"
            cancelled.add(name_key(old))
            skipped.append((remote_dir, old, None, [why]))
    return accepted, skipped


def collect(remote_dir, a):
    """Percorre o diretório (e subpastas, se --recursive) e monta o plano.

    O plano já sai na ordem de execução: primeiro o conteúdo das subpastas,
    depois os itens desta pasta (assim uma pasta só é renomeada depois do
    que está dentro dela).
    """
    plan = []  # (diretório, nome_antigo, nome_novo, notas)
    items = list_dir(remote_dir)
    SNAPSHOT[remote_dir] = sorted(n for n, _ in items)
    wishes, own_skipped = [], []

    for name, is_dir in items:
        if is_dir:
            if a.recursive:
                plan += collect(join_remote(remote_dir, name), a)
            if not a.include_folders:
                continue
        if a.filter and not fnmatch.fnmatch(name, a.filter):
            continue
        if a.ext and not name.lower().endswith(a.ext.lower()):
            continue

        # Exclusão sobre o nome original, antes de qualquer transformação.
        exclusion = excluded_affix(name, is_dir, a)
        if exclusion:
            own_skipped.append((remote_dir, name, None, [exclusion]))
            continue

        # filtro por tamanho do título (nome sem a extensão, antes de alterar)
        size = title_length(name, is_dir)
        if a.longer_than is not None and size <= a.longer_than:
            own_skipped.append((remote_dir, name, None,
                                [f"título com {size} caracteres, filtro: mais de {a.longer_than}"]))
            continue
        if a.shorter_than is not None and size >= a.shorter_than:
            own_skipped.append((remote_dir, name, None,
                                [f"título com {size} caracteres, filtro: menos de {a.shorter_than}"]))
            continue

        new, notes = transform(name, is_dir, a)
        if new == name:
            own_skipped.append((remote_dir, name, None, notes or ["sem alteração"]))
        elif (not new.strip()) or (not is_dir and not os.path.splitext(new)[0]):
            own_skipped.append((remote_dir, name, None, ["resultaria em nome vazio"]))
        elif "/" in new:
            own_skipped.append((remote_dir, name, None, ["o novo nome teria '/'"]))
        else:
            wishes.append((name, is_dir, new, notes))

    accepted, conflicts = resolve_conflicts(remote_dir, items, wishes, a)
    return plan + accepted + own_skipped + conflicts


def passes_filters(name, is_dir, a):
    """True se o arquivo passa em --filter, --ext e nos filtros de tamanho."""
    if a.filter and not fnmatch.fnmatch(name, a.filter):
        return False
    if not is_dir and a.ext and not name.lower().endswith(a.ext.lower()):
        return False
    if excluded_affix(name, is_dir, a):
        return False
    size = title_length(name, is_dir)
    if a.longer_than is not None and size <= a.longer_than:
        return False
    if a.shorter_than is not None and size >= a.shorter_than:
        return False
    return True


def count_tree(remote_dir, a, rows):
    """Conta arquivos por pasta. Retorna (arquivos, total_arquivos, subpastas).

    rows recebe (pasta, arquivos_filtrados, total_arquivos, subpastas) de cada
    pasta visitada.
    """
    items = list_dir(remote_dir)
    files = [n for n, d in items if not d]
    dirs = [n for n, d in items if d]
    hit = sum(1 for n in files if passes_filters(n, False, a))
    rows.append((remote_dir, hit, len(files), len(dirs)))
    if a.recursive:
        for d in dirs:
            count_tree(join_remote(remote_dir, d), a, rows)


def run_count(a):
    rows = []
    count_tree(a.pasta, a, rows)
    filtered = any([a.filter, a.ext, a.longer_than is not None,
                    a.shorter_than is not None, a.exclude_prefix,
                    a.exclude_suffix])

    print(f"\n=== Contagem: {a.pasta} {'(com subpastas)' if a.recursive else '(só esta pasta)'} ===\n")
    width = max(len(r[0]) for r in rows)
    for pasta, hit, total, subs in rows:
        extra = f"  ({hit} no filtro)" if filtered else ""
        print(f"  {pasta.ljust(width)}  {total:>6} arquivo(s){extra}  {subs:>4} subpasta(s)")

    tot_files = sum(r[2] for r in rows)
    tot_hit = sum(r[1] for r in rows)
    tot_dirs = sum(r[3] for r in rows)

    # Resumo no fim da listagem; a última linha é sempre o total de arquivos.
    line = "-" * max(50, width + 40)
    print(f"\n  {line}")
    if a.recursive:
        print(f"  Pastas percorridas:  {len(rows)} (a principal + {len(rows) - 1} subpasta(s))")
    else:
        print(f"  Subpastas:           {tot_dirs} (não percorridas)")
        if tot_dirs:
            print("  Os arquivos dentro das subpastas não foram contados. "
                  "Use -r para incluí-los.")
    if filtered:
        print(f"  Passam nos filtros:  {tot_hit} arquivo(s)")
    escopo = "pasta e subpastas" if a.recursive else "só esta pasta"
    print(f"  {line}")
    print(f"  TOTAL DE ARQUIVOS:   {tot_files}  ({escopo})")
    print(f"  {line}\n")


def main():
    p = argparse.ArgumentParser(
        description="Renomeia arquivos em lote no MEGA (via MEGAcmd).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("pasta", help="Pasta remota no MEGA, ex.: /Fotos/Jogos")
    p.add_argument("--add-prefix", metavar="TXT")
    p.add_argument("--remove-prefix", metavar="TXT")
    p.add_argument("--add-suffix", metavar="TXT")
    p.add_argument("--remove-suffix", metavar="TXT")
    p.add_argument("--exclude-prefix", metavar="TXT", action="append",
                   help="ignora inteiramente nomes que começam com TXT "
                        "(antes das alterações; pode repetir)")
    p.add_argument("--exclude-suffix", metavar="TXT", action="append",
                   help="ignora inteiramente nomes que terminam em TXT, "
                        "antes da extensão (pode repetir)")
    p.add_argument("--remove-segment", metavar="TXT", action="append",
                   help="trecho a remover (pode repetir)")
    p.add_argument("--replace", nargs=2, metavar=("DE", "PARA"), action="append",
                   help='substitui DE por PARA (pode repetir); PARA pode ser ""')
    p.add_argument("--delete-chars", nargs=2, metavar=("POS", "QTD"),
                   action="append",
                   help="apaga QTD caracteres a partir de POS "
                        "(1 = primeiro; -1 = último antes da extensão). Pode repetir")
    p.add_argument("--regex", action="store_true",
                   help="interpreta --replace e --remove-segment como regex")
    p.add_argument("--filter", metavar="PADRAO",
                   help='só processa nomes que casem com o padrão, ex.: "*.jpg"')
    p.add_argument("--ext", metavar=".EXT",
                   help="só processa arquivos com esta extensão, ex.: .mp4")
    p.add_argument("--longer-than", metavar="N", type=int,
                   help="só processa títulos com MAIS de N caracteres "
                        "(contados sem a extensão)")
    p.add_argument("--shorter-than", metavar="N", type=int,
                   help="só processa títulos com MENOS de N caracteres "
                        "(contados sem a extensão)")
    p.add_argument("--ignore-case", action="store_true",
                   help="ignora maiúsculas/minúsculas nas comparações")
    p.add_argument("--recursive", "-r", action="store_true",
                   help="inclui subpastas")
    p.add_argument("--include-folders", action="store_true",
                   help="também renomeia pastas (por padrão só arquivos)")
    p.add_argument("--on-conflict", choices=["skip", "number"], default="skip",
                   help="se o novo nome já existir: skip = não renomeia (padrão); "
                        "number = acrescenta ' (1)', ' (2)'...")
    p.add_argument("--count", "-c", action="store_true",
                   help="só conta os arquivos (por pasta e no total), sem renomear; "
                        "use -r para incluir subpastas")
    p.add_argument("--dry-run", "-n", action="store_true",
                   help="só mostra o que seria feito, sem renomear")
    p.add_argument("--yes", "-y", action="store_true",
                   help="não pede confirmação")
    a = p.parse_args()

    # Proteção: no PowerShell, um argumento vazio ("") pode ser descartado
    # antes de chegar ao Python. Aí o argparse usa a opção seguinte (ex.: -r)
    # como texto e ela deixa de valer. Detecta e para antes de qualquer coisa.
    options = set(p._option_string_actions)
    text_values = [v for pair in (a.replace or []) for v in pair]
    text_values += [a.add_prefix, a.remove_prefix, a.add_suffix,
                    a.remove_suffix] + list(a.remove_segment or [])
    text_values += (a.exclude_prefix or []) + (a.exclude_suffix or [])
    for v in text_values:
        if v in options:
            p.error(
                f"o texto '{v}' é o nome de uma opção do script. Provavelmente "
                "o PowerShell descartou um argumento vazio (\"\") e a opção "
                f"{v} foi lida como texto. Para apagar um trecho, use "
                "--remove-segment \"TRECHO\" no lugar de --replace \"TRECHO\" \"\"."
            )

    for opt in ("exclude_prefix", "exclude_suffix"):
        if any(value == "" for value in getattr(a, opt) or []):
            p.error(f"--{opt.replace('_', '-')} não aceita valor vazio")

    if a.delete_chars:
        parsed = []
        for pos_txt, qtd_txt in a.delete_chars:
            try:
                pos, qtd = int(pos_txt), int(qtd_txt)
            except ValueError:
                p.error(f"--delete-chars espera dois números inteiros, recebeu: {pos_txt} {qtd_txt}")
            if pos == 0:
                p.error("--delete-chars: a posição começa em 1 (ou -1 para contar do fim); 0 não existe")
            if qtd < 1:
                p.error("--delete-chars: a quantidade deve ser 1 ou mais")
            parsed.append((pos, qtd))
        a.delete_chars = parsed

    for opt in ("longer_than", "shorter_than"):
        val = getattr(a, opt)
        if val is not None and val < 0:
            p.error(f"--{opt.replace('_', '-')} deve ser 0 ou mais")
    if (a.longer_than is not None and a.shorter_than is not None
            and a.shorter_than - a.longer_than < 2):
        p.error(f"nenhum título pode ter mais de {a.longer_than} e menos de "
                f"{a.shorter_than} caracteres; confira os limites")

    if a.regex:
        for pat in [o for o, _ in (a.replace or [])] + (a.remove_segment or []):
            try:
                re.compile(pat)
            except re.error as e:
                p.error(f"expressão regular inválida '{pat}': {e}")

    has_ops = any([a.add_prefix, a.remove_prefix, a.add_suffix,
                   a.remove_suffix, a.remove_segment, a.replace, a.delete_chars])
    if a.count:
        if has_ops:
            p.error("--count só conta arquivos; rode a renomeação em outro comando")
        check_login()
        run_count(a)
        return
    if not has_ops:
        p.error("informe ao menos uma operação (--add-prefix, --replace, --delete-chars, etc.) "
                "ou use --count para só contar os arquivos")

    check_login()
    plan = collect(a.pasta, a)

    to_rename = [x for x in plan if x[2]]
    skipped = [x for x in plan if not x[2]]

    print(f"\n=== Pasta: {a.pasta} ===\n")
    for d, old, new, notes in to_rename:
        info = [n for n in notes if "numerado" in n]
        extra = f"  ({'; '.join(info)})" if info else ""
        print(f"  RENOMEAR  {join_remote(d, old)}  ->  {new}{extra}")
    for d, old, _, notes in skipped:
        print(f"  IGNORAR   {join_remote(d, old)}  ({'; '.join(notes)})")
    print(f"\nTotal: {len(to_rename)} a renomear, {len(skipped)} ignorado(s).")

    if not to_rename:
        return
    if a.dry_run:
        print("\n(dry-run: nada foi alterado)")
        return
    if not a.yes:
        if input("\nConfirmar renomeação? [s/N] ").strip().lower() not in ("s", "sim", "y"):
            print("Cancelado.")
            return

    # Confere se as pastas mudaram desde a listagem (ex.: enquanto a
    # confirmação estava na tela, ou por outro dispositivo sincronizando).
    for d in sorted({x[0] for x in to_rename}):
        now = sorted(n for n, _ in list_dir(d))
        if now != SNAPSHOT.get(d):
            sys.exit(f"\nERRO: o conteúdo de '{d}' mudou depois da listagem. "
                     "Nada foi renomeado. Rode o comando de novo.")

    ok = fail = held = 0
    # nomes que continuam ocupados porque a renomeação do dono falhou
    blocked = set()
    for d, old, new, _ in to_rename:
        if (d, name_key(new)) in blocked:
            held += 1
            blocked.add((d, name_key(old)))
            print(f"  PULADO {old}: '{new}' continua ocupado porque a "
                  "renomeação anterior falhou")
            continue
        code, out, err = mega("mv", join_remote(d, old), join_remote(d, new))
        if code == 0:
            ok += 1
            print(f"  OK     {old} -> {new}")
        else:
            fail += 1
            blocked.add((d, name_key(old)))
            print(f"  FALHOU {old}: {(err or out).strip()}")
    msg = f"\nConcluído: {ok} renomeado(s), {fail} falha(s)"
    if held:
        msg += f", {held} pulado(s) por causa das falhas"
    print(msg + ".")


if __name__ == "__main__":
    main()
