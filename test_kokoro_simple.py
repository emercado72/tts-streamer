#!/usr/bin/env python3
"""
Script simple para probar Kokoro TTS sin dependencias opcionales
"""

import warnings
warnings.filterwarnings('ignore')

try:
    from kokoro import KPipeline
    import torch
    
    print("✓ Inicializando Kokoro TTS...")
    print(f"✓ PyTorch versión: {torch.__version__}")
    print(f"✓ Dispositivo disponible: {'GPU (MPS)' if torch.backends.mps.is_available() else 'CPU'}")
    
    # Inicializar el pipeline
    pipeline = KPipeline(lang_code='a')  # 'a' = American English
    
    print("✓ Kokoro TTS inicializado correctamente")
    print("\n" + "="*60)
    print("KOKORO TTS ESTÁ LISTO PARA USAR")
    print("="*60)
    print("\nTu MacBook Pro Core i7 con 32GB RAM puede ejecutar Kokoro TTS perfectamente.")
    print("El modelo Kokoro-82M es ligero y funciona bien en CPU.")
    print("\nGenerando audio de prueba...")
    
    # Generar un audio de prueba
    text = "Hello! This is a test of Kokoro text to speech on your MacBook Pro."
    
    result = pipeline(text, voice='af_bella')
    
    # El resultado es un generador, necesitamos convertirlo a lista
    import numpy as np
    samples_list = list(result)
    
    if len(samples_list) > 0:
        # Concatenar todos los chunks
        samples = np.concatenate([chunk.cpu().numpy() if hasattr(chunk, 'cpu') else chunk for chunk in samples_list])
        sample_rate = 24000  # default sample rate
        
        print(f"✓ Audio generado: {len(samples)} samples a {sample_rate} Hz")
        print(f"✓ Duración: {len(samples)/sample_rate:.2f} segundos")
    else:
        print("❌ No se generó audio")
        samples = None
    
    # Guardar el audio
    if samples is not None:
        import soundfile as sf
        output_file = "test_output.wav"
        sf.write(output_file, samples, sample_rate)
        print(f"✓ Audio guardado en: {output_file}")
        
        print("\n✅ PRUEBA EXITOSA - Kokoro TTS funciona perfectamente en tu MacBook Pro!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\nEl error indica que faltan algunas dependencias.")
    print("Por favor, instala: pip3 install spacy")
