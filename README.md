# Site da Corretora CSC

Site oficial da CSC com o portfólio de jazidas minerais e imóveis rurais, em sete idiomas (pt, en, es, de, ar, zh, ja), com o dossiê completo de cada ativo liberado por e-mail.

Endereço: https://corretora-csc.github.io (GitHub Pages, grátis, sem domínio próprio).

## Como está organizado

| Pasta | O que tem |
|---|---|
| `src/data.py` | Endereço do site, câmbio, contato e os números de cada ativo |
| `src/i18n/*.py` | Textos do site e dos ativos, um arquivo por idioma |
| `src/style.css` | Visual do site |
| `src/build.py` | Gerador: monta o site inteiro em `docs/` |
| `src/map_geo.json` | Contornos do mapa (gerado por `src/tools/make_map_geo.py`) |
| `src/static/` | Imagem de compartilhamento, logo e favicon (gerados por `src/tools/make_images.py`) |
| `src/tools/check_sigilo.py` | Confere se algum dado sigiloso entrou no site |
| `docs/` | Site pronto, publicado pelo GitHub Pages. Não editar à mão |

## Atualizar o site

1. Mude os dados em `src/data.py` ou os textos em `src/i18n/` (sempre nos sete idiomas).
2. Rode `python src/build.py` (só precisa do Python, sem bibliotecas extras).
3. Rode `python src/tools/check_sigilo.py` e confira que não aparece nada.
4. Faça commit de `src/` e `docs/` e dê push na `main`. O GitHub Pages publica sozinho em 1 ou 2 minutos.

## Publicação

Settings → Pages → Source: "Deploy from a branch" → Branch `main`, pasta `/docs` → Save.

## Regras do conteúdo

- Nada que identifique o ativo antes do NDA: titular, números de processo na ANM, coordenadas, poligonal, KML, laudos com nome do titular.
- Preço só quando a CSC autorizou. Em reais, mostrar também o dólar estimado, arredondado para cima com uma casa decimal.
- Marca "CSC" ou "Corretora CSC". Sandoval Carvalho aparece só como contato responsável.
- Sem travessão nos textos.
- Este repositório é público: nada interno entra aqui, nem em commit que depois seja apagado.

## Formulários (pedido de dossiê e negociação)
Os formulários enviam para um script do Google (Apps Script) publicado como app da Web na conta sandovalcarvalho10@gmail.com, projeto "CSC Formulários do site". O script avisa o Sandoval com cópia para o Leo, manda o e-mail de boas-vindas (português e inglês) para quem pede o dossiê e registra tudo na planilha "CSC · Contatos do site".
- O código do script é gerado em `apps-script/Code.gs` pelo `src/build.py`. Ao mudar nomes de ativos ou textos, cole o novo código no projeto e publique uma nova versão em Implantar > Gerenciar implantações (a URL continua a mesma).
- A URL do app da Web fica em `FORM_ENDPOINT` (`src/data.py`).
