# mancer-linux

[![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-yellow.svg)](LICENSE)

🇺🇸 [Read in English](README.en.md)

Driver para Linux que mostra a temperatura e o uso da CPU e da GPU no display dos water coolers **MANCER**.

No Windows, essa função vem do software oficial da MANCER (MANCER V1.1 / SendTemp). Este projeto faz o mesmo no Linux: um script Python sem dependências extras que roda como serviço systemd.

> Projeto independente e não oficial, sem vínculo com a MANCER.

## O que aparece no display

| Campo | Fonte no Linux |
|---|---|
| Temperatura da CPU | `k10temp` / `zenpower` (AMD) ou `coretemp` (Intel) |
| Temperatura da GPU | `amdgpu` / `radeon` / `nouveau`, ou `nvidia-smi` (NVIDIA proprietário) |
| Uso da CPU | `/proc/stat` |
| Uso da RAM | `/proc/meminfo` |
| Uso da GPU | `gpu_busy_percent` (AMD) ou `nvidia-smi` |

Os valores são atualizados uma vez por segundo.

## Compatibilidade

- Water coolers MANCER com display que aparecem no USB como `aa88:8666`. Para conferir:
  ```bash
  lsusb | grep -i aa88:8666
  ```
- Qualquer distribuição com systemd e Python 3. Testado no Fedora.

## Instalação

```bash
git clone https://github.com/vbmcpy/mancer-drivers-mysticg1360-linux.git mancer-linux
cd mancer-linux

# 1. Veja se os valores estão sendo lidos (não envia nada ao cooler)
python3 mancer-linux.py --print

# 2. Instale como serviço (inicia agora e a cada boot)
sudo bash install.sh
```

O instalador copia o script para `/usr/local/bin/mancer-linux` e cria o serviço `mancer-linux.service`.

## Uso

```bash
systemctl status mancer-linux          # estado do serviço
sudo journalctl -u mancer-linux -f     # log em tempo real
sudo systemctl restart mancer-linux    # reinicia
```

O serviço aguenta o cooler ser desconectado e o PC suspender: ele reconecta sozinho.

## Calibração

Alguns Ryzen informam a temperatura (Tctl) 10 °C ou 20 °C acima da real. Para corrigir, edite o serviço:

```bash
sudo systemctl edit mancer-linux
```

e adicione:

```ini
[Service]
Environment=MANCER_CPU_OFFSET=-10
```

| Variável | Padrão | Efeito |
|---|---|---|
| `MANCER_CPU_OFFSET` | `0` | Soma N °C à temperatura da CPU |
| `MANCER_GPU_OFFSET` | `0` | Soma N °C à temperatura da GPU |
| `MANCER_INTERVAL` | `1` | Intervalo entre atualizações, em segundos |

Depois, rode `sudo systemctl restart mancer-linux`.

## Desinstalação

```bash
sudo systemctl disable --now mancer-linux
sudo rm /etc/systemd/system/mancer-linux.service /usr/local/bin/mancer-linux
sudo rm -rf /etc/systemd/system/mancer-linux.service.d
sudo systemctl daemon-reload
```

## Problemas comuns

- **`cooler AA88:8666 não encontrado`**: o cooler não foi detectado. Confira o cabo USB interno e o `lsusb`.
- **Temperatura da CPU em 0**: o sensor não foi encontrado. Rode `sensors` (pacote `lm_sensors`) e veja se a CPU aparece.
- **GPU NVIDIA em 0**: instale o driver proprietário, que traz o `nvidia-smi`.

## Como funciona

O cooler é um dispositivo USB HID (`0xAA88:0x8666`). A cada ciclo, o script escreve no `/dev/hidrawN` um relatório de 24 bytes:

| Byte | Conteúdo |
|---|---|
| 0 | Report ID (`0`) |
| 1 | Temperatura da CPU (°C) |
| 2 | Temperatura da GPU (°C) |
| 3 | Uso da CPU (%) |
| 4 | Uso da RAM (%) |
| 5 | `0` |
| 6 | Uso da GPU (%) |
| 7–23 | `0` |

Para verificar a montagem do pacote: `python3 mancer-linux.py --selftest`.

## Licença

Este projeto está sob a **Licença MIT**. Copyright (c) 2026 vbmcpy.

Você pode usar, copiar, modificar, mesclar, publicar, distribuir, sublicenciar e vender cópias deste software, inclusive para fins comerciais, desde que o aviso de copyright e o texto da licença sejam mantidos em todas as cópias ou partes substanciais do software.

O software é fornecido "no estado em que se encontra", sem garantia de nenhum tipo. Os autores não se responsabilizam por nenhum dano decorrente do seu uso, inclusive ao seu hardware.

Texto completo (em inglês, que é a versão válida): [LICENSE](LICENSE).
