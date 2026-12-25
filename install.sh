#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo 'Execute como usuário normal. O instalador solicita sudo na etapa de sistema.' >&2
    exit 1
fi
case "${1:-}" in
    --check|"") ;;
    *) echo 'Uso: ./install.sh [--check]' >&2; exit 2 ;;
esac
/usr/bin/python3 -I scripts/manage.py check
if [ "${1:-}" = --check ]; then exit 0; fi
if [ ! -r dist/painel.html ] || [ ! -r dist/LICENCAS.txt ]; then
    echo 'Abra o pacote da versão publicada ou execute make build na cópia do código.' >&2
    exit 1
fi
echo 'O instalador verificará a BIOS e consultará o controlador. A primeira instalação preserva o modo atual.'
sudo /usr/bin/python3 -I scripts/manage.py install
/usr/bin/python3 -I scripts/manage.py autostart
echo 'Instalação concluída. Abra Ventoinha Daten no menu do Xubuntu.'
