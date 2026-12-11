#!/usr/bin/env python3
"""Confere se src/ e docs/ têm algum dado que só pode sair após o NDA.
Uso: python3 src/tools/check_sigilo.py [arquivo_de_termos]

Os nomes de titulares e outros termos proibidos ficam FORA do repositório,
num arquivo com uma expressão regular por linha (padrão: ../privado/sigilo.txt,
ao lado da pasta do repositório). Sem esse arquivo, roda só as checagens genéricas."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GENERIC = [
    (r"\b\d{3}\.\d{3}/(19|20)\d{2}\b", "número de processo na ANM"),
    (r"\b\d{5,6}/(19|20)\d{2}\b", "número de processo no formato do SIGMINE"),
    (r"\d{1,2}°\s?\d{1,2}'\s?\d{1,2}", "coordenada em graus, minutos e segundos"),
    (r"\b\d{2}\.\d{3}\.\d{3}/0001-\d{2}\b", "CNPJ (só o da CSC é permitido)"),
]
ALLOWED = {"32.750.851/0001-48"}  # CNPJ da própria CSC


def main():
    terms_file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "privado" / "sigilo.txt"
    checks = list(GENERIC)
    if terms_file.exists():
        for line in terms_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                checks.append((line, "termo da lista de sigilo"))
        print(f"lista de sigilo: {terms_file} ({len(checks) - len(GENERIC)} termos)")
    else:
        print(f"aviso: {terms_file} não encontrado; rodando só as checagens genéricas")
    hits = 0
    for folder in ("src", "docs"):
        for f in (ROOT / folder).rglob("*"):
            if not f.is_file() or f.suffix in (".png", ".pyc") or f.name == "check_sigilo.py":
                continue
            text = f.read_text(encoding="utf-8", errors="ignore")
            for pat, why in checks:
                for m in re.finditer(pat, text, re.IGNORECASE):
                    if m.group(0) in ALLOWED:
                        continue
                    hits += 1
                    print(f"  {f.relative_to(ROOT)}: {why}: {m.group(0)!r}")
    print("ok, nada encontrado" if hits == 0 else f"{hits} ocorrência(s): corrigir antes do commit")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
