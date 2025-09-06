import os
import json
import datetime

# Dicionário para armazenar as informações dos pacientes pelo seu ID
pacientes = {}

pasta_origem = "pacs_receiver"

def mensagem_hl7(mensagem_hl7):
    with open(mensagem_hl7, 'r') as arquivo_hl7:
        linhas = arquivo_hl7.readlines()

    id_paciente = ""
    nome_paciente = ""
    tipo_exame = ""
    data_requisicao = ""
    id_pedido = ""
    
    for linha in linhas:
        campos = linha.split('|')

        if campos[0] == "MSH":
            data_requisicao = campos[6]

        elif campos[0] == "PID":
            id_paciente = campos[3]
            nome_paciente = campos[5]

        elif campos[0] == "OBR":
            tipo_exame = campos[5]

        elif campos[0] == "ORC":
            id_pedido = campos[2]

    return id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido





def criar_exame(id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido, observacoes):
    # Construir a mensagem HL7
    mensagem_hl7 = f"MSH|^~\&|PACS|PACS_APP|AIDA|AIDA_APP|{data_requisicao}||ORU^R01|MSG0001|P|2.5|||AL|\n"
    mensagem_hl7 += f"PID|||{id_paciente}||{nome_paciente}|||||||\n"
    mensagem_hl7 += f"ORC|RE|{id_pedido}|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}||CM|||||\n"
    mensagem_hl7 += f"OBR|1|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}|{tipo_exame}|{tipo_exame}|||||||F|{datetime.datetime.now().strftime('%Y%m%d')}||||||||||\n"
    mensagem_hl7 += f"OBX|1|TX|||Obs:|{observacoes}||||||F||||||\n"

    # guardar o conteúdo da mensagem em um arquivo HL7
    pasta_destino = "pacs_sender"
    nome_arquivo_hl7 = f"{pasta_destino}/exame_{id_paciente}_{id_pedido}.hl7"
    with open(nome_arquivo_hl7, "w") as arquivo_hl7:
        arquivo_hl7.write(mensagem_hl7)

    return mensagem_hl7



def confirmacao_exame_realizado(id_paciente, nome_paciente, tipo_exame,data_requisicao, id_pedido):
    # Construir a mensagem HL7 de confirmação de exame realizado
    mensagem_hl7 = f"MSH|^~\&|PACS|PACS_APP|AIDA|AIDA_APP|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}||ORM^O01|A|P|2.5|||AL|\n"
    mensagem_hl7 += f"PID|||{id_paciente}||{nome_paciente}||||||\n"
    mensagem_hl7 += f"PV1||O|RAD||||||||||||||||\n"
    mensagem_hl7 += f"ORC|CM|{id_pedido}|{data_requisicao}||||||{datetime.datetime.now().strftime('%Y%m%d')}|\n"
    mensagem_hl7 += f"OBR|01|||{tipo_exame}|||||||||||EXAME REALIZADO COM SUCESSO||||||||||0|||||\n"

    # Enviar a mensagem HL7 para a pasta pacs_sender
    pasta_destino = "pacs_sender"
    nome_arquivo = f"{pasta_destino}/confirmacao_exame_{id_paciente}_{id_pedido}.hl7"
    with open(nome_arquivo, "w") as arquivo:
        arquivo.write(mensagem_hl7)




def carregar_dicionario_pacientes():
    if os.path.exists("pacs_pacientes.json"):
        with open("pacs_pacientes.json", "r") as arquivo_json:
            return json.load(arquivo_json)
    else:
        return {}
    

def guardar_dicionario_pacientes():
    with open("pacs_pacientes.json", "w") as arquivo_json:
        json.dump(pacientes, arquivo_json, indent=4)


pacientes = carregar_dicionario_pacientes()



def processar_mensagem(mensagem_hl7): # VAI BUSCAR O TIPO DE MENSAGEM "NW" OU "CA"
    with open(mensagem_hl7, 'r') as arquivo_hl7:
        linhas = arquivo_hl7.readlines()

    tipo_mensagem = ""
    
    for linha in linhas:
        campos = linha.split('|')
        if campos[0] == "ORC":
            tipo_mensagem = campos[1]

            if tipo_mensagem == "NW":
                return processar_novo_pedido(mensagem_hl7)
            
            elif tipo_mensagem == "CA":
                return cancelar_pedido(mensagem_hl7)
            
            else:
                print("ERRO")




def cancelar_pedido(caminho_arquivo):

    mensagens = ler_mensagens(pasta_origem)

    id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido = mensagem_hl7(caminho_arquivo)

    msg_eliminar = None

    for mensagem in mensagens:
        with open(f"{pasta_origem}/{mensagem}", 'r') as arquivo_hl7:
            linhas = arquivo_hl7.readlines()

            tipo_mensagem = ""
    
            for linha in linhas:
                campos = linha.split('|')
                if campos[0] == "ORC":
                    tipo_mensagem = campos[1]
                    id_pedido_msg = campos[2]

                elif campos[0] == "PID":
                    id_paciente_msg = campos[3]
            #print("DEBUG:", id_paciente, id_paciente_msg, id_pedido, id_pedido_msg, tipo_mensagem)
            if tipo_mensagem == "NW" and id_paciente == id_paciente_msg and id_pedido == id_pedido_msg:
                msg_eliminar = mensagem
    
    if msg_eliminar:

        os.remove(f"{pasta_origem}/{msg_eliminar}")
        os.remove(caminho_arquivo)
        confirmacao_cancelar_pedido(id_paciente, id_pedido)
        print("Exame Cancelado com Sucesso!")

    else:                            
        print("Pedido que se pretendia eliminar não existe.")



def confirmacao_cancelar_pedido(id_paciente,id_pedido):

    # Construir a mensagem HL7 de cancelamento de exame
    mensagem_hl7 = f"MSH|^~\&|PACS|PACS_APP|AIDA|AIDA_APP|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}||ORM^O01||P|2.5|||AL|\n"
    mensagem_hl7 += f"PID|||{id_paciente}|||||||||||||||\n"
    mensagem_hl7 += f"PV1||I|INT||||||||||||||||\n"
    mensagem_hl7 += f"ORC|CA|{id_pedido}||||||||\n"  # Marcação de cancelamento
    mensagem_hl7 += f"OBR|01||Cancelamento realizado com sucesso ||||||||||||||||||||||||||||\n"

    pasta_destino = 'pacs_sender'
    nome_arquivo = f"{pasta_destino}/cancelamento_exame_{id_paciente}_{id_pedido}.hl7"
    with open(nome_arquivo, 'w') as arquivo:
        arquivo.write(mensagem_hl7)



def processar_novo_pedido(caminho_arquivo): 

    mensagens = ler_mensagens(pasta_origem)

    id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido = mensagem_hl7(caminho_arquivo)

    msg_verificar = None

    for mensagem in mensagens:
        with open(f"{pasta_origem}/{mensagem}", 'r') as arquivo_hl7:
            linhas = arquivo_hl7.readlines()

            tipo_mensagem = ""
    
            for linha in linhas:
                campos = linha.split('|')
                if campos[0] == "ORC":
                    tipo_mensagem = campos[1]
                    id_pedido_msg = campos[2]
                    
                elif campos[0] == "PID":
                    id_paciente_msg = campos[3]
                
            if tipo_mensagem == "CA" and id_paciente == id_paciente_msg and id_pedido == id_pedido_msg:   
                msg_verificar = mensagem
    
    if msg_verificar != None:

        os.remove(f"{pasta_origem}/{msg_verificar}")
        os.remove(caminho_arquivo)
        confirmacao_cancelar_pedido(id_paciente, id_pedido)
        print(f"Ao processar o pedido de exame {id_pedido} do paciente com o ID {id_paciente}, verificou-se a existência de um pedido de cancelamento para esse mesmo pedido.")

    else:

        observacoes = input("Introduza as observações: ")

        if id_paciente in pacientes:
            print(f"Paciente já existe. Adicionando novo pedido.")

            novo_id_pedido = f"{len(pacientes[id_paciente]['pedidos']) + 1:03d}"
            pacientes[id_paciente]["pedidos"].append({
                "id_pedido": novo_id_pedido,
                "tipo_exame": tipo_exame,
                "data_requisicao": data_requisicao,
                "relatorio": f"relatorio{novo_id_pedido}_id{id_paciente}.pdf"
            })
        else:
            print(f"Novo paciente {id_paciente}. Adicionando novo paciente na base de dados.")
            pacientes[id_paciente] = {
                "nome": nome_paciente,
                "pedidos": [{
                    "id_pedido": "001",
                    "tipo_exame": tipo_exame,
                    "data_requisicao": data_requisicao,
                    "relatorio": f"relatorio001_id{id_paciente}.pdf"
                }]
            }

        relatorio_pdf = criar_exame(id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido, observacoes)
        print(f"Exame realizado para o paciente {nome_paciente} (ID: {id_paciente})")

        confirmacao_exame_realizado(id_paciente, nome_paciente, tipo_exame, data_requisicao, id_pedido)

        os.remove(caminho_arquivo)

        guardar_dicionario_pacientes()


def ler_mensagens(pasta_origem):

    mensagens = [arquivo for arquivo in os.listdir(pasta_origem) if arquivo.endswith(".hl7")]
    return mensagens



def consultar_mensagens(pasta_origem):

    print("CONSULTAR MENSAGENS:")
    
    mensagens = ler_mensagens(pasta_origem)

    if not mensagens:
        print("Não há novas mensagens.")
        return None
    
    else:
        for i, mensagem in enumerate(mensagens, 1):
            print(f"{i}. {mensagem}")
        opcao = input("Escolha o número da mensagem para processar ou 0 para sair: ")

        if opcao == "0":
            return None
        
        else:
            try:
                indice_mensagem = int(opcao) - 1
                if indice_mensagem >= 0 and indice_mensagem < len(mensagens):
                    return os.path.join(pasta_origem, mensagens[indice_mensagem])  # Retorna o tuplo
                
                else:
                    print("Opção inválida. Por favor, escolha uma opção válida.")
                    return consultar_mensagens()
                
            except ValueError:
                print("Opção inválida. Por favor, escolha uma opção válida.")
                return consultar_mensagens()




def menu():
    while True:
        print("Menu:")
        print("1. Consultar Mensagens")
        print("2. Sair")

        escolha = input("Escolha uma opção: ")

        if escolha == "1":
            arquivo_hl7 = consultar_mensagens(pasta_origem)
            if arquivo_hl7:
                processar_mensagem(arquivo_hl7)

        elif escolha == "2":
            print("Saindo do programa...")
            guardar_dicionario_pacientes()
            break

        else:
            print("Opção inválida. Por favor, escolha novamente.")


if __name__ == "__main__":
    menu()