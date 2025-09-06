import os
import json
import datetime

pasta_rececao = "aida_receiver"

def enviar_requisicao_exame(id_paciente, nome_paciente, tipo_exame, data_requisicao):

    id_pedido = atualizar_dicionario_pacientes(id_paciente, nome_paciente, tipo_exame, data_requisicao)
    # Construir a mensagem HL7 de requisição de exame
    mensagem_hl7 = f"MSH|^~\&|AIDA|AIDA_APP|PACS|PACS_APP|{data_requisicao}||ORM^O01|MSG0001|P|2.5|||AL|\n"
    mensagem_hl7 += f"PID|||{id_paciente}||{nome_paciente}||||19411012|F||||||||||28006303|\n"
    mensagem_hl7 += f"PV1||I|INT||||||||||||||||15002727|\n"
    mensagem_hl7 += f"ORC|NW|{id_pedido}||||||||\n"  
    mensagem_hl7 += f"OBR|01||||{tipo_exame}|||||||||||^^^|||CR|RXE||||||30||\n"  

   
    pasta_destino = 'aida_sender'
    nome_arquivo = f"{pasta_destino}/requisicao_exame_{id_paciente}_{id_pedido}.hl7"
    with open(nome_arquivo, 'w') as arquivo:
        arquivo.write(mensagem_hl7)





def cancelar_requisicao_exame(id_paciente, id_pedido):
    # Construir a mensagem HL7 de cancelamento de exame
    mensagem_hl7 = f"MSH|^~\&|AIDA|AIDA_APP|PACS|PACS_APP|{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}||ORM^O01||P|2.5|||AL|\n"
    mensagem_hl7 += f"PID|||{id_paciente}|||||||||||||||\n"
    mensagem_hl7 += f"PV1||I|INT||||||||||||||||\n"
    mensagem_hl7 += f"ORC|CA|{id_pedido}||||||||\n"  
    mensagem_hl7 += f"OBR|01||||||||||||||||||||||||||||||\n"

    pasta_destino = 'aida_sender'
    nome_arquivo = f"{pasta_destino}/cancelamento_exame_{id_paciente}_{id_pedido}.hl7"
    with open(nome_arquivo, 'w') as arquivo:
        arquivo.write(mensagem_hl7)

    print("Pedido de exame cancelado com sucesso!")


    

def atualizar_dicionario_pacientes(id_paciente, nome_paciente, tipo_exame, data_requisicao):
    nome_arquivo_json = 'aida_pacientes.json'
    
    if os.path.exists(nome_arquivo_json):
        with open(nome_arquivo_json, 'r') as arquivo:
            pacientes = json.load(arquivo)

    novo_id_pedido = "001"

    if id_paciente in pacientes:
        print(f"Paciente {nome_paciente} (ID: {id_paciente}) já existe. Adicionando novo pedido.")

        if "pedidos" not in pacientes[id_paciente]:
            pacientes[id_paciente]["pedidos"] = []

        novo_id_pedido = f"{len(pacientes[id_paciente]['pedidos']) + 1:03d}"
        pacientes[id_paciente]["pedidos"].append({
            "id_pedido": novo_id_pedido,
            "tipo_exame": tipo_exame,
            "data_requisicao": data_requisicao,
            "estado": "Pendente",
            "relatorio": ""
        })
    else:
        print(f"Novo paciente {nome_paciente} (ID: {id_paciente}). Adicionando informações.")
        pacientes[id_paciente] = {
            "nome": nome_paciente,
            "pedidos": [{
                "id_pedido": novo_id_pedido,
                "tipo_exame": tipo_exame,
                "data_requisicao": data_requisicao,
                "estado": "Pendente",
                "relatorio": ""
            }]
        }

    with open(nome_arquivo_json, 'w') as arquivo:
        json.dump(pacientes, arquivo, indent=4)

    return novo_id_pedido


def ler_mensagens(pasta_rececao):

    mensagens = [arquivo for arquivo in os.listdir(pasta_rececao) if arquivo.endswith(".hl7")]
    return mensagens



def consultar_estado_exame(id_paciente, id_pedido):

    mensagens = ler_mensagens(pasta_rececao)

    msg_estado = None

    for mensagem in mensagens:
        with open(f"{pasta_rececao}/{mensagem}", 'r') as arquivo_hl7:
            linhas = arquivo_hl7.readlines()

            tipo_mensagem = ""
    
            for linha in linhas:
                campos = linha.split('|')
                if campos[0] == "ORC":
                    tipo_mensagem = campos[1]
                    id_pedido_msg = campos[2]

                elif campos[0] == "PID":
                    id_paciente_msg = campos[3]

            if (tipo_mensagem == "CA" or tipo_mensagem == "CM") and id_paciente == id_paciente_msg and id_pedido == id_pedido_msg:
                msg_estado = mensagem
                break


    if msg_estado:

        if tipo_mensagem == "CA":

            if id_paciente in pacientes:
                for pedido in pacientes[id_paciente]["pedidos"]:
                    if pedido["estado"] == "Pendente":
                        pedido["estado"] = "Cancelado"
                        pedido["relatorio"] = "Não realizado"
                        break

                print("O seu exame foi cancelado com sucesso!")
                os.remove(f"{pasta_rececao}/{mensagem}")
                guardar_dicionario_pacientes(pacientes)
                
        elif tipo_mensagem == "CM":

            if id_paciente in pacientes:
                for pedido in pacientes[id_paciente]["pedidos"]:
                    if pedido["estado"] == "Pendente":
                        pedido["estado"] = "Realizado"
                        break
                
                print("O seu exame foi realizado com sucesso!")
                os.remove(f"{pasta_rececao}/{mensagem}")
                guardar_dicionario_pacientes(pacientes)
   


        else:
            print("Nenhuma mensagem encontrada")


def consultar_relatorio_exame(id_paciente,id_pedido):
    pasta_relatorios = 'aida_receiver'
    relatorio_pdf = f"exame_{id_paciente}_{id_pedido}.hl7"

    if os.path.exists(os.path.join(pasta_relatorios, relatorio_pdf)):
        print(f"Relatório do exame {id_pedido} do paciente ID {id_paciente} encontrado:\n")
        print(relatorio_pdf)

        if id_paciente in pacientes:
            for pedido in pacientes[id_paciente]["pedidos"]:
                if pedido["id_pedido"] == id_pedido:
                        pedido["relatorio"] = relatorio_pdf
                        break

        with open(f"{pasta_rececao}/{relatorio_pdf}", 'r') as arquivo_hl7:
            linhas = arquivo_hl7.readlines()

            print(" RELATÓRIO:\n")

            for linha in linhas:
                print(linha)
 
        os.remove(os.path.join(pasta_relatorios, relatorio_pdf))
        guardar_dicionario_pacientes(pacientes)

    else:
        print(f"Relatório do exame {id_pedido} do paciente ID {id_paciente} não encontrado.")



def carregar_dicionario_pacientes():
    if os.path.exists("aida_pacientes.json"):
        with open("aida_pacientes.json", "r") as arquivo_json:
            return json.load(arquivo_json)
    else:
        return {}


def guardar_dicionario_pacientes(pacientes):
    with open("aida_pacientes.json", "w") as arquivo_json:
        json.dump(pacientes, arquivo_json, indent=4)


pacientes = carregar_dicionario_pacientes()

def menu():
    while True:
        print("Menu:")
        print("1. Pedir Exame")
        print("2. Cancelar Pedido de Exame")
        print("3. Consultar Relatório de Exame")
        print("4. Consultar Estado Exame")
        print("5. Sair")

        escolha = input("Escolha uma opção: ")

        if escolha == "1":
            id_paciente = input("ID do Paciente: ")
            nome_paciente = input("Nome do Paciente: ")
            tipo_exame = input("Tipo de Exame: ")
            data_requisicao = input("Data da Requisição (YYYY-MM-DD HH:MM:SS): ")
            enviar_requisicao_exame(id_paciente, nome_paciente, tipo_exame, data_requisicao)
            print("Requisição de exame enviada com sucesso!")

        elif escolha == "2":
            id_paciente = input("ID do Paciente: ")
            id_pedido = input("ID do Pedido: ")
            cancelar_requisicao_exame(id_paciente, id_pedido)

        elif escolha == "3":
            id_paciente = input("ID do Paciente: ")
            id_pedido = input("ID do Pedido: ")
            consultar_relatorio_exame(id_paciente, id_pedido)

        elif escolha == "4":
            id_paciente = input("ID do Paciente: ")
            id_pedido = input("ID do Pedido: ")
            consultar_estado_exame(id_paciente, id_pedido)

        elif escolha == "5":
            print("Saindo do programa...")
            break
        else:
            print("Opção inválida. Por favor, escolha novamente.")
if __name__ == "__main__":
    menu()