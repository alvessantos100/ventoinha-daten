# Compatibilidade e limites

O [manual da Daten, página 12](https://www.daten.com.br/files/06c479ee2b3dc1a7acca50cbd5e83f6005Manual%20do%20Usu%C3%A1rio%20Notebook%20DCM3A-4.pdf#page=12) identifica o Fn+F5 como a tecla de alternância entre os modos básico e silencioso. O aplicativo chama o primeiro de **Forte**. O boost do processador é uma configuração separada.

## Equipamento de referência

| Identificação | Valor validado |
| --- | --- |
| Fabricante | Daten Tecnologia Ltda |
| Notebook | DCM3A-4 |
| Placa | DAA4 |
| BIOS | N.1.00DAT07 |
| Versão do controlador embarcado | 1.0 |
| Ambiente de teste | Xubuntu 24.04 LTS, Xfce 4.18, X11 |
| Kernel do teste | 7.0.0-44-generic |
| Processador observado | AMD Ryzen 3 PRO 4450U |

O modelo comercial sozinho não garante compatibilidade. O controlador verifica os campos de identificação, o trecho da tabela DSDT que define os métodos ACPI usados, o dispositivo INOU, o identificador do controlador e a ausência de drivers conflitantes. O kernel precisa expor `/sys/kernel/debug/acpi/acpidbg` e permitir o acesso administrativo.

**Se uma verificação falhar, mantenha o controle pelo teclado.** Uma atualização de BIOS ou de kernel pode impedir o acesso. Não retire as verificações nem desative as proteções do sistema para forçar uma instalação.

## O que medimos

No notebook de referência, duas pressões do Fn+F5 permitiram comparar a rotação e o indicador nos dois perfis. Uma segunda verificação reproduziu o ciclo por software e recuperou o perfil anterior.

| Etapa observada | Rotação aproximada |
| --- | ---: |
| Forte antes do teste por software | 7.384 RPM |
| Após alguns segundos em Silencioso | 6.573 RPM |
| Após o retorno a Forte | 7.384 RPM |

São amostras de um equipamento sob carga. Elas não definem velocidades fixas, limites térmicos ou ganhos de desempenho. O firmware ajusta a rotação. O aplicativo não grava uma nova BIOS nem edita a curva térmica.

## Alcance dos testes

- O seletor físico, a consulta de RPM e a troca por software foram comparados no DCM3A-4.
- O serviço salvou e recuperou o perfil ao ser parado e iniciado. A lógica de suspensão e retomada foi testada com um controlador simulado.
- O teste inicial não incluiu uma reinicialização completa nem uma suspensão física. Uma queda de energia pode impedir que a última troca pelo teclado seja salva.
- Não há validação em outros modelos. O projeto usa uma interface de depuração ACPI, sem suporte oficial da Daten.

O [driver Uniwill do Linux](https://github.com/torvalds/linux/blob/v7.0/drivers/platform/x86/uniwill/uniwill-acpi.c) e a [documentação da interface](https://github.com/torvalds/linux/blob/v7.0/Documentation/wmi/devices/uniwill-laptop.rst) serviram de referência técnica. A identificação comum da interface não comprova que dois notebooks usam os mesmos comandos.
