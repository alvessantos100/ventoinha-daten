#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo 'Execute como usuário normal. A remoção solicita sudo na etapa de sistema.' >&2
    exit 1
fi
echo 'Encerre o aplicativo em “Sair da bandeja” antes de continuar.'
sudo /usr/bin/python3 -I scripts/manage.py uninstall
/usr/bin/python3 -I scripts/manage.py remove-autostart
echo 'Remoção concluída. O perfil térmico atual foi mantido.'
