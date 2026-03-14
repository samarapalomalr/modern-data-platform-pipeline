import sys
import os

# Adiciona a raiz do projeto ao PYTHONPATH
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def main():
    print("🚀 Iniciando pipeline completo...")

    # INGESTÃO
    import ingestion.extract_csv
    print("✅ Ingestão concluída")

    # LIMPEZA
    import processing.clean_data
    print("✅ Limpeza concluída")

    # VALIDAÇÃO
    import processing.validation
    print("✅ Validação concluída")

    # TRANSFORMAÇÃO
    import processing.transform_data
    print("✅ Transformação concluída")

    print("🎉 Pipeline executado com sucesso!")


if __name__ == "__main__":
    main()



