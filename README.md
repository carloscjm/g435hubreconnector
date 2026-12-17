# G435 Hub Reconnector

Utilitário independente para Windows que verifica e recupera a conexão LIGHTSPEED do Logitech G435 com o receptor USB original.

**[Baixar G435-Reparo.exe para Windows x64](https://github.com/carloscjm/g435hubreconnector/raw/refs/heads/main/bin/G435-Reparo.exe)**

O executável é portátil e sem assinatura digital. O Windows pode exibir um aviso. A ferramenta é experimental e não tem vínculo com a Logitech.

## Como usar

1. Conecte um único receptor e ligue o fone perto dele. Pause o áudio e feche o atualizador de firmware.
2. Abra o aplicativo e clique em **Verificar conexão**. Se já estiver conectado, confira a saída de áudio do Windows.
3. Se estiver desconectado e piscando em ciano lento, segure **POWER + MUTE** por cerca de dez segundos. Solte quando a luz ciano piscar rapidamente.
4. Clique em **Parear meu G435**. Confira se o endereço exibido pertence ao seu fone antes de confirmar. O pareamento pode substituir o vínculo anterior.
5. Aguarde a confirmação antes de remover o receptor. Se o fone sair do modo de busca, repita o passo 3.

O programa procura o fone novamente após a confirmação. A operação exige anúncios repetidos de um único aparelho com o mesmo endereço. O endereço fica apenas na memória.

## Compatibilidade e limites

O código de pareamento recuperou a conexão de um G435 com receptor USB `046D:0ACB` no Windows 11. A versão para distribuição passou por simulações e autoteste da interface. Ela reconhece apenas fones com o nome anunciado `G435 Bluetooth Gaming Headset` e prefixo `40:58:99`. Outros modelos e revisões podem não funcionar.

## Gerar o executável

Em um PowerShell no Windows com Python 3.12 x64 e Tkinter, execute os comandos abaixo na pasta do projeto.

```powershell
python -m venv .venv
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m pip install pyinstaller==6.22.3
.\build.ps1
```

O script executa os testes, gera `bin/G435-Reparo.exe` e testa a inicialização sem enviar comandos USB. Para abrir a interface pelo código, use `python app.py`.

## Diagnóstico pela linha de comando
Use com um único receptor USB 046D:0ACB, Windows e Python 3.10 ou mais recente.
Não requer pacotes adicionais. Abra o PowerShell nesta pasta.

1. Para identificar o receptor sem entrar em manutenção, execute `python .\diagnostico.py`.
2. Para consultar a conexão, ligue o fone no modo LIGHTSPEED, próximo ao receptor.
   Feche o atualizador e outros programas que acessem o receptor. Pause o áudio.
   Não faça a consulta durante atualizações ou chamadas.
3. Execute uma única vez `python .\diagnostico.py --consultar`. Aguarde o término.
   O áudio e o microfone podem parar temporariamente. O protocolo é experimental.
   Se a saída do modo de manutenção falhar, desconecte e reconecte o receptor após o programa fechar.

## Interpretação

- Conectado indica que o receptor informa um vínculo ativo naquele instante. Teste o áudio separadamente.
- Sem conexão também ocorre com o fone desligado, distante ou em modo Bluetooth.
  O teste sozinho não distingue perda de pareamento de falha física.
- Inconclusivo indica falha na comunicação ou resposta desconhecida. Não deduza que o receptor está quebrado.

O programa solicita entrada em manutenção, consulta o estado e solicita saída.
Não envia comandos de atualização, alteração de pareamento ou consulta de bateria.
A execução sem argumentos apenas enumera as interfaces locais.
Para rodar testes simulados sem acessar o receptor, use `python -B -m unittest -v`.

[Referência técnica independente](https://github.com/deddroid/logitech-g435-battery/blob/main/docs/PROTOCOL.md)

## Busca experimental

Com o fone próximo em ciano rápido, use `python .\busca.py --buscar`.
A busca dura dez segundos. O programa solicita o encerramento da busca e a saída
do modo de manutenção mesmo se a leitura falhar. Evite executá-lo ao mesmo tempo
que o diagnóstico ou qualquer atualizador. Não há comando de pareamento.
O programa procura a sequência G435 nos dados recebidos em memória, sem salvar
nomes ou endereços. Encontrar o nome não comprova identidade ou pareamento.
Alguns anúncios podem não conter um nome legível.
[Exemplo independente de busca](https://gist.github.com/endes0/e802a8a35fdf1fc27abf5db21e3a396b)

## Pareamento experimental

O script separado parear.py pode alterar o vínculo do receptor. Só use com o
endereço de seis bytes do seu próprio G435 verificado em uma busca anterior.
O argumento é --parear seguido de 12 dígitos hexadecimais na ordem convencional.
A operação ignora receptores já conectados, exige dois anúncios correspondentes
e recusa múltiplos candidatos. A consulta de conexão após o pedido é independente.
O comando E5 segue a montagem observada na biblioteca AWToolLIB2 do atualizador
G435Update 3.1.1.14 da Logitech, com modo 00 e perfil FF antes do endereço.
Não rode durante atualização de firmware.

[Referência do protocolo de pareamento](https://dev.to/endes/usb-hid-down-the-rabbit-hole-logitech-g435-dongle-33if)

