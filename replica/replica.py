import socket
import sys
import os

TAM_MAX = 1024
TAM_FILA = 5

def envia_dados(sockfd, dados):

    # Precisa fazer esse check se n ta dando erro sem ele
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
#        dados += byte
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



def escuta_servidor(connfd, diretorio):

    # Recebe a msg do server primario
    msg = recebe_dados(connfd)
    partes = msg.split()

    if len(partes) != 4 or partes[0] != "REPLICATE":
        print("Msg de replicacao invalida recebida")
        connfd.close()
        return
    
    # Pega os dados da msg
    operacao, cliente_id, arq_nome, tam_arq_str = partes

    # Por via das duvidas
    tam_arq = int(tam_arq_str)

    client_storage_path = os.path.join(diretorio, f"cliente_{cliente_id}")
    os.makedirs(client_storage_path, exist_ok=True)

    arq_path = os.path.join(client_storage_path, arq_nome)
    
    #envia_dados(connfd, "OK_REPLCIA\n")
    envia_dados(connfd, "OK_TO_SEND\n")

    bytes_recebidos = 0
    with open(arq_path, 'wb') as arq:
        while bytes_recebidos < tam_arq:
            tam = min(TAM_MAX, tam_arq - bytes_recebidos) # Ler so oq falta
            dados = connfd.recv(tam)
            if not dados:
                break
            arq.write(dados)
            bytes_recebidos += len(dados)

    if bytes_recebidos == tam_arq:
        envia_dados(connfd, "SUCESSO\n")
        print(f"Arquivo '{arq_nome}' recebido. Armazenamento local concluído.")



def main():
    
    if len(sys.argv) != 3:
        print("Eh assim: python replica.py <port> <dir>")
        return

    porta = int(sys.argv[1])
    diretorio = sys.argv[2]

    os.makedirs(diretorio, exist_ok=True)

    sockfd = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sockfd.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sockfd.bind(('', porta))

    sockfd.listen(TAM_FILA)

    print("Aguardando conexões do Servidor Primário...")

    while True:

        # Cada repilca aceita o server
        connfd, addr = sockfd.accept()
        escuta_servidor(connfd, diretorio)

main()