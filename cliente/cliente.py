import socket
import sys
import os

TAM_MAX = 1024

# Faz o envio de dados pelo socket
def envia_dados(sockfd, dados):

    if isinstance(dados, str):
        dados = dados.encode('utf-8')

    total_enviado = 0
    total = len(dados)

    while total_enviado < total:
        enviado = sockfd.send(dados[total_enviado:]) # Envia a partir do total_enviado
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

# Aqui eh mais para receber informacoes tipo size e a operacao de upload ou list,
# nao recebe bytes dos proprios arqs
def recebe_dados(sockfd):

    dados = bytearray()

    while True:

        byte = sockfd.recv(1)

        if not byte:
            break

        dados.extend(byte)
        if byte == b'\n':
            break

    # Msgs estao chegando c/ uns espacos nd a ver sem o stirp
    return dados.decode('utf-8').strip()



def upload_arq(sockfd, arq_path):

    # Verifica se o arq existe
    if not os.path.isfile(arq_path):
        print("Arq n existe")
        return

    # Pega o nome e tam dele, caso exista
    nome_arq = os.path.basename(arq_path)
    tam_arq = os.path.getsize(arq_path)

    #envia_dados(sockfd, f"UPLOAD {nome_arq} SIZE {tam_arq}\n")

    envia_dados(sockfd, f"UPLOAD {nome_arq}\n")
    envia_dados(sockfd, f"SIZE {tam_arq}\n")

    # Espera confirmacao do server
    resposta = recebe_dados(sockfd)
    if resposta != "OK_TO_SEND":
        print("Servidor n ta pronto p/ receber o arq")
        return

    bytes_enviados = 0
    with open(arq_path, "rb") as arq:
        # Enquanto n enviou td o arq
        while bytes_enviados < tam_arq:
            dados = arq.read(TAM_MAX)
            envia_dados(sockfd, dados)
            bytes_enviados += len(dados)

    # Espera confirmacao q tds as replicas foram feitas
    resposta = recebe_dados(sockfd)
    print(resposta)
    

def listar_arqs(sockfd):
    envia_dados(sockfd, f"LIST\n")
    resposta = recebe_dados(sockfd)
    print(resposta)



def main():

    if len(sys.argv) != 4:
        print("Eh assim: python cliente.py <id> <host> <port>")
        return

    id = sys.argv[1]
    host = sys.argv[2]
    port = sys.argv[3]

    sockfd = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sockfd.connect((host, int(port)))

    print("Conexão criada com o servidor primário.")

    # Envia p/ o server o id do cliente
    envia_dados(sockfd, f"{id}\n")

    while True:

        entrada = input("> ")

        partes = entrada.split()
        
        op = partes[0]

        if op == "exit":
            envia_dados(sockfd, "EXIT\n")
            break
        elif op == "upload" and len(partes) == 2:
            upload_arq(sockfd, partes[1])
        elif op == "list" and len(partes) == 1:
            listar_arqs(sockfd)
        else:
            print("Digite um comando valido")


main()