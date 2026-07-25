import sys
import socket
import os

# Enum pras replicas pra facilitar a configuracao
REPLICAS = [
    ('127.0.0.1', 9000),
    ('127.0.0.1', 9001),
    ('127.0.0.1', 9002),
]

TAM_MAX = 1024
TAM_FILA = 5
NUM_REPLICAS = 3

def envia_dados(sockfd, dados):

    if isinstance(dados, str):
        dados = dados.encode('utf-8')  

    total_enviado = 0
    total = len(dados)

    while total_enviado < total:
        enviado = sockfd.send(dados[total_enviado:])
        total_enviado += enviado




# Faz o recebimento de dados pelo socket
#def recebe_dados(sockfd):
#
#
#    while True:
#
#        byte = sockfd.recv(1)
#        if not byte:
#            break
#            
#        dados += 
#
#        # Para no \n
#        if byte == b'\n':
#            break
#   
#    return dados.decode('utf-8')

def recebe_dados(sockfd):

    dados = bytearray()

    while True:

        byte = sockfd.recv(1)

        if not byte:
            break

        dados.extend(byte)
        if byte == b'\n':
            break

    # Msgs estao chegando erradas sem o stirp
    return dados.decode('utf-8').strip()



# Envia o arquivo para as replicas
def envia_replicas(cliente_id, arq_nome, arq_path, tam_arq):

    print("Iniciando processo de replicação...")

    count = 0

    # Para cada replica
    for i, (replica_host, replica_port) in enumerate(REPLICAS):

        id_replica = i + 1

        # Conecta na replica
        replica_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        replica_sock.settimeout(5.0) # Timeout de 5s
        replica_sock.connect((replica_host, replica_port))

        # Envia a msg de replicacao
        replica = f"REPLICATE {cliente_id} {arq_nome} {tam_arq}\n"
        envia_dados(replica_sock, replica.encode('utf-8'))

        # Espera a confirmacao da replica
        resposta = recebe_dados(replica_sock)
        if resposta != "OK_TO_SEND":
            print(f"[Réplica {id_replica}] NAO OK: {resposta}")
            replica_sock.close()
            continue

        # Envia o arquivo
        with open(arq_path, 'rb') as f:
            bytes_enviados = 0
            while bytes_enviados < tam_arq:
                dados = f.read(TAM_MAX)
                if not dados:
                    break
                envia_dados(replica_sock, dados)
                bytes_enviados += len(dados)

        # Espera a confirmacao q as replicas deram certo
        resposta = recebe_dados(replica_sock)
        if resposta == "SUCESSO":
            print(f"[Réplica {id_replica}] OK")
            count += 1 # Mais uma replica com sucesso

    return count



# Recebe o upload de um arquivo do cliente
def recebe_upload(sockfd, arq_nome, diretorio, cliente_id):

    print("Operação solicitada: upload")

    recebido = recebe_dados(sockfd)
    if not recebido.startswith("SIZE "): # Verifica se eh o formato certo
        print(f"Erro: Esperado tam_arq, recebido: {recebido}")
        envia_dados(sockfd, "ERRO: Formato inválido para upload\n")
        return
    
    tam_arq = int(recebido.split()[1])

    path_cliente = os.path.join(diretorio, f"cliente_{cliente_id}")
    os.makedirs(path_cliente, exist_ok=True) # Cria o dir do cliente, se n existir
    arq_path = os.path.join(path_cliente, arq_nome)

    envia_dados(sockfd, b"OK_TO_SEND\n")

    # Recebe o arquivo
    bytes_recebidos = 0
    with open(arq_path, 'wb') as f:
        while bytes_recebidos < tam_arq:
            tam = min(TAM_MAX, tam_arq - bytes_recebidos)
            dados = sockfd.recv(tam)
            if not dados:
                break
            f.write(dados)
            bytes_recebidos += len(dados)

    print(f"Arquivo '{arq_nome}' recebido. Armazenamento local concluído.")

    # Inicia a replicacao
    sucesso = envia_replicas(cliente_id, arq_nome, arq_path, tam_arq)

    # Sucesso em tds as replicas
    if sucesso == NUM_REPLICAS:
        print("Replicação concluída com sucesso. Enviando confirmação ao cliente.")
        msg = f"Envio concluído. Arquivo replicado com sucesso para {NUM_REPLICAS} servidores réplica.\n"
        envia_dados(sockfd, msg)
    else:
        print("Falha na replicação, sucesso em {sucesso} réplicas apenas")
        msg = f"Falha na replicação do arquivo\n"
        envia_dados(sockfd,msg)



# Envia a lista de arquivos do cliente
def envia_lista(sockfd, cliente_id, diretorio):

    print("Operação solicitada: list")
    print("Recuperando listagem dos arquivos locais.")
    
    cliente_path = os.path.join(diretorio, f"cliente_{cliente_id}")

    arqs = []
    if os.path.exists(cliente_path): # Se o dir do cliente existe
        arqs = os.listdir(cliente_path) # Pega os arquivos nele

    if not arqs: # Se n tem arquivos
        envia_dados(sockfd, "(Nenhum arquivo encontrado)\n")
    else:
        # Junta com espaco e adiciona um \n no final
        resposta = " ".join(arqs) + "\n"
        envia_dados(sockfd, resposta.encode('utf-8'))


# Recebe dados do cliente e trata as operacoes
def escuta_cliente(connfd, cliente_addr, diretorio):

    try:
        cliente_id = recebe_dados(connfd)
        if not cliente_id:
            print(f"Erro de conexao com {cliente_addr}")
            return
    except Exception:
        return
    
    print(f"Conexão com cliente [{cliente_id}] estabelecida.")

    while True:
        try:
            recebido = recebe_dados(connfd)
            if not recebido: # Evitar o server crashar qnd o cliente nao desconecta corretamente
                print(f"O cliente [{cliente_id}] desconectou")
                break

            partes = recebido.split()
            if not partes:
                continue
            comando = partes[0]
            if not comando:
                continue

            if comando == "UPLOAD":
                recebe_upload(connfd, partes[1], diretorio, cliente_id)
            elif comando == "LIST":
                envia_lista(connfd, cliente_id, diretorio)
            elif comando == "EXIT":
                print(f"O cliente [{cliente_id}] desconectou")
                break
            else:
                print(f"Comando invalido recebido de [{cliente_id}]: {comando}")
                envia_dados(connfd, "Comando invalido\n")
        except Exception as e:
            print(f"Erro na conexao com o cliente [{cliente_id}]: {e}")
            break



def main():

    if len(sys.argv) != 3:
        print("Eh assim: python server.py <port> <dir>")
        return

    porta = int(sys.argv[1])
    diretorio = sys.argv[2]

    os.makedirs(diretorio, exist_ok=True)

    sockfd = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sockfd.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sockfd.bind(('', porta))

    sockfd.listen(TAM_FILA)

    print("Aguardando conexões de clientes...")   

    # Loop principal do servidor
    while True:

        # Aceita conexao de cliente so por vez
        connfd, cliente_addr = sockfd.accept()

        #escuta_cliente(connfd, cliente_addr)
        escuta_cliente(connfd, cliente_addr, diretorio)

        connfd.close()

main()