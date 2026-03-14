import os
import shutil


def main():
    # Caminhos
    ARCHIVE_PATH = os.path.join(os.path.dirname(__file__), "../archive")
    RAW_PATH = os.path.join(os.path.dirname(__file__), "../storage/raw")

    # Cria a pasta RAW se não existir
    os.makedirs(RAW_PATH, exist_ok=True)

    # Lista arquivos CSV no archive
    csv_files = [f for f in os.listdir(ARCHIVE_PATH) if f.endswith(".csv")]

    print(f"Arquivos encontrados em archive: {csv_files}")

    # Copia arquivos para RAW
    for file in csv_files:
        src = os.path.join(ARCHIVE_PATH, file)
        dst = os.path.join(RAW_PATH, file)
        shutil.copy(src, dst)
        print(f"Arquivo {file} copiado para RAW.")

    print("Ingestão de CSVs concluída com sucesso!")


# Executa apenas se rodar este arquivo diretamente
if __name__ == "__main__":
    main()

