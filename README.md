#Ecolink — Sistema de Gestão e Monitoramento de Resíduos

Sistema desenvolvido para otimizar a coleta e o gerenciamento de resíduos orgânicos entre restaurantes e fazendas, com foco em automação de processos, organização de dados e apoio à tomada de decisão em contextos de gestão pública e sustentabilidade.

---

#Funcionalidades

- **Cadastro de usuários** — restaurantes e fazendas, com geocodificação automática do endereço via Google Maps API

- **Registro de resíduos** — restaurantes registram tipo, volume e data dos resíduos gerados
  
- **Monitoramento inteligente** — identifica automaticamente resíduos prontos para coleta com base em volume acumulado e dias armazenados

- **Solicitação de coleta** — restaurantes solicitam coletas manualmente; fazendas visualizam, aceitam e agendam

- **Roteamento por proximidade** — seleciona a fazenda mais próxima e compatível com o tipo/volume de resíduo usando a fórmula de Haversine

- **Gestão de coletas** — fazendas podem agendar, finalizar ou excluir coletas com controle de status

- **Armazenamento em nuvem** — todos os dados são persistidos em planilhas Google Sheets via API

-+-

#Tecnologias Utilizadas

| Tecnologia | Uso |
-+-
| Python | Linguagem principal |
| Pandas | Manipulação e validação de dados |
| gspread | Integração com Google Sheets |
| Google Maps API | Geocodificação e geolocalização |
| Google Cloud Platform | Autenticação via Service Account |
| Haversine (math) | Cálculo de distância entre coordenadas |
| hashlib (SHA-256) | Criptografia de senhas |

-+-

# Estrutura de Dados:

# Planilha de Restaurantes
| Campo | Descrição |
-+-
| Nome da Empresa | Nome do restaurante |
| Email / Senha | Credenciais de acesso (senha em SHA-256) |
| Endereço | Endereço completo |
| Latitude / Longitude | Coordenadas geradas automaticamente |
| URL da Planilha de Resíduos | Link para a planilha individual do restaurante |

#Planilha de Resíduos (por restaurante)
| Campo | Descrição |
-+-
| Data | Data do registro |
| Tipo de Resíduo | Ex: Orgânico, Plástico |
| Volume (kg) | Quantidade gerada |
| Descrição | Observações adicionais |
| Latitude / Longitude | Localização do restaurante |

# Planilha de Solicitações de Coleta
| Campo | Descrição |
-+-
| Restaurante | Nome do solicitante |
| Tipo de Resíduo / Volume | Dados do resíduo |
| Status | Pendente → Aceito → Agendado → Finalizado |
| Data Agendada | Definida pela fazenda |
| Fazenda Responsável | Preenchido ao aceitar |

-+-

#Como Executar:

#Pré-requisitos:

```bash
pip install gspread googlemaps pandas
```

#Configuração

1. Crie um projeto no [Google Cloud Console](https://console.cloud.google.com/)
2. Ative as APIs: **Google Sheets**, **Google Drive** e **Google Maps**
3. Gere uma **Service Account** e baixe o arquivo `.json` de credenciais
4. Substitua no código:
   - `'json aq'` → caminho para o arquivo `.json`
   - `'chave api aq'` → sua chave da Google Maps API
5. Crie as planilhas base no Google Sheets:
   - `dados de restaurantes`
   - `dados de fazendas`
   - `Solicitações de Coleta`

# Execução

```bash
python ecolink.py
```

-+-

# Fluxo do Sistema

```
Restaurante cadastra resíduos
        ↓
Sistema monitora volume e dias armazenados
        ↓
Restaurante solicita coleta manual
        ↓
Fazenda visualiza solicitações pendentes
        ↓
Fazenda aceita → agenda → finaliza coleta
```

-+-

# Potencial de Impacto

O Ecolink foi concebido com aplicação direta em **gestão pública de resíduos urbanos**, podendo ser integrado a políticas municipais de sustentabilidade, logística de coleta seletiva e programas de economia circular.

-+-

# Autor

**Caio Correia de Oliveira**  
[LinkedIn](https://www.linkedin.com/in/caio-oliveira-0ba31131137a/) · [GitHub](https://github.com/Caio-Oliviera)
