# MEGA Renamer

*Outros idiomas: [English](README-en.md) · [Español](README-es.md)*

---

[Script Python](mega_renamer.py) para renomear arquivos em lote no MEGA. Permite adicionar ou remover prefixos e sufixos, substituir texto e apagar caracteres por posição. Em arquivos, as operações preservam a última extensão.

## Primeiros passos

Instale o [Python 3](https://www.python.org/downloads/) e o [MEGAcmd](https://mega.io/cmd). Os comandos `mega-*` devem estar no PATH. No MEGAcmdShell, execute `login seu@email.com` e informe a senha quando solicitada. Abra um terminal na pasta que contém o script. No Linux e no macOS, use `python3` se necessário.

```sh
python mega_renamer.py /Fotos --count -r
python mega_renamer.py /Fotos --add-prefix IMG_ --ext .jpg --dry-run
```

O primeiro comando conta os arquivos da pasta remota e das subpastas. O segundo simula a adição de um prefixo aos arquivos JPG da pasta indicada. Confira a lista antes de retirar `--dry-run` e confirmar a renomeação.

Para evitar duplicar identificadores em lotes mistos, use `--exclude-prefix` e/ou `--exclude-suffix`. Cada opção pode ser repetida: se o nome original (sem a extensão) começar ou terminar com **qualquer** um dos textos indicados, o arquivo será totalmente ignorado. A comparação diferencia maiúsculas/minúsculas, a menos que você acrescente `--ignore-case`.

```sh
python mega_renamer.py /Fotos --add-prefix novo_ --exclude-prefix IMG_ --exclude-prefix antigo_ --dry-run
python mega_renamer.py /Fotos --add-suffix _2026 --exclude-suffix _2025 --exclude-suffix _final --dry-run
```

O próprio `--add-prefix`/`--add-suffix` já evita repetir o **mesmo** texto; as novas opções protegem arquivos com **outros** marcadores. Os filtros também podem ser usados com `--count` para informar quantos arquivos passam neles.

Use `--recursive` para percorrer subpastas e `--include-folders` para renomear também pastas. Em caso de conflito, o padrão é ignorar o item. Com `--on-conflict number`, o script acrescenta o primeiro número disponível. Consulte todas as opções com `python mega_renamer.py --help`.

## Tutorial

Baixe o HTML no idioma desejado e abra-o no navegador. O índice, a alternância de tema e os botões para copiar comandos funcionam no próprio arquivo.

[Português](tutorial_mega_renamer.html) · [Español](tutorial_mega_renamer-es.html) · [English](tutorial_mega_renamer-en.html)

## 👤 Autoria e desenvolvimento

Este utilitário de linha de comando foi desenvolvido de forma independente por Pablo Phillipe Cândido dos Santos para organizar arquivos no MEGA. Ele permite simular e aplicar mudanças de nome em lote por meio do MEGAcmd.

Ferramentas de inteligência artificial generativa auxiliaram o desenvolvimento. A concepção, a implementação, a integração e a verificação do projeto são de responsabilidade do autor.

[Currículo Lattes](http://lattes.cnpq.br/9500873674712528)
