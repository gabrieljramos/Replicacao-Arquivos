# Sistema de Replicação de Arquivos (Distributed File Replication System)

Um sistema distribuído de replicação de arquivos baseado no modelo cliente-servidor, desenvolvido em Python utilizando a biblioteca nativa de sockets TCP (`SOCK_STREAM`).

O projeto permite que múltiplos clientes enviem arquivos para um **Servidor Primário**, que assume a responsabilidade de armazenar os dados localmente e propagar/replicar os arquivos sequencialmente para **Servidores Réplica**.

---

## 📐 Arquitetura do Sistema

O sistema é composto por três tipos de nós/processos:
1. **Cliente (`cliente.py`):** Interface de linha de comando para interação do usuário. Permite realizar upload de arquivos e solicitar a listagem de arquivos armazenados no servidor.
2. **Servidor Primário (`server.py`):** Atua como o ponto central de coordenação. Recebe requisições de clientes, salva arquivos no diretório do cliente e gerencia a replicação síncrona para as réplicas configuradas.
3. **Servidores Réplica (`replica.py`):** Nós de armazenamento secundários que escutam em portas distintas e mantêm cópias redundantes dos arquivos.

---

## ⚙️ Funcionalidades Principais

- **Upload de Arquivos (`upload <caminho>`):**
  - Transferência de arquivos via socket TCP com leitura/envio fragmentado em buffers fixos (1024 bytes).
  - Protocolo de handshake leve (`SIZE <tam>` -> `OK_TO_SEND`) para validação do tamanho antes da transferência de dados brutos.
  - Replicação síncrona com confirmação de sucesso (`SUCESSO`) de cada réplica.
- **Listagem de Arquivos (`list`):**
  - Consulta e exibição dos arquivos mantidos no ambiente do cliente.
- **Isolamento por Cliente:**
  - Armazenamento segregado em pastas individuais (`cliente_<id>`) tanto no servidor primário quanto nas réplicas.
- **Tratamento de Exceções & Timeouts:**
  - Utilização de `settimeout` nas conexões com réplicas para evitar bloqueios indeterminados no servidor primário.

---
