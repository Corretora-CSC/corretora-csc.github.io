# Instruções para o Claude neste repositório

Site estático da Corretora CSC, publicado pelo GitHub Pages em https://corretora-csc.github.io. Leia o README.md para a estrutura.

**Este repositório é público.** Tudo que for commitado aqui, mesmo que apagado depois, pode ser visto por qualquer pessoa.

## Fluxo
- Edite só `src/`. Depois rode `python3 src/build.py` e faça commit de `src/` e `docs/` juntos.
- `docs/` é gerado; nunca edite à mão.
- Push na `main` publica no GitHub Pages (Source: branch `main`, pasta `/docs`).
- Antes do commit, confira: links internos sem quebra, JSON-LD válido, sitemap válido e `python3 src/tools/check_sigilo.py` sem ocorrências.

## Sigilo (obrigatório)
Este repositório nunca recebe dados internos da corretora: nomes de titulares, números de processo, coordenadas exatas, poligonais, KML/KMZ, NDAs, contratos, mandatos, condições de negociação ou preços que a CSC não autorizou.

A lista de termos proibidos fica fora do repositório, de propósito:
- no computador do Leo: `Corretora-CSC/privado/sigilo.txt` (ao lado da pasta do repositório)
- no projeto "Sandoval Projetos" do claude.ai: `claude/sigilo-site.md`

Numa sessão sem a pasta local, copie a lista do projeto para um arquivo temporário fora do repositório e passe o caminho: `python3 src/tools/check_sigilo.py /tmp/sigilo.txt`. Nunca salve essa lista dentro do repositório.

## Conteúdo
- Sete idiomas sempre sincronizados: pt, en, es, de, ar (RTL), zh (simplificado), ja.
- Dossiês completos ficam em `src/dossies/<slug>/` (só português) e saem em `docs/dossie/<slug>/`, com noindex, bloqueio por e-mail e formulário de negociação. O bloqueio só registra o contato; qualquer pessoa com o link vê o arquivo, então o dossiê segue as mesmas regras de sigilo do resto do site.
- Formulários enviam pelo FormSubmit para `FORM_TO`, com cópia para `FORM_CC` (`src/data.py`).
- Valores em reais vêm com o dólar estimado (`FX` em `src/data.py`), arredondado para cima com uma casa decimal.
- Marca "CSC" ou "Corretora CSC"; Sandoval Carvalho só como contato.
- Sem travessão em nenhum texto do site.
- Preço só aparece quando a CSC autorizou; os demais ativos ficam "sob consulta".
