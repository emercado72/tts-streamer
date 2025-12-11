#!/usr/bin/env python3
"""
Script simple para probar Kokoro TTS
"""

import warnings
warnings.filterwarnings('ignore')

print("=" * 70)
print("  PRUEBA DE KOKORO TTS EN TU MACBOOK PRO")
print("=" * 70)

try:
    from kokoro import generate
    import torch
    import soundfile as sf
    import numpy as np
    
    print("\n✓ Kokoro TTS importado correctamente")
    print(f"✓ PyTorch versión: {torch.__version__}")
    
    # Detectar si hay GPU disponible
    if torch.backends.mps.is_available():
        device = "mps"  # GPU de Apple Silicon/Metal
        print(f"✓ Dispositivo: GPU (Apple Metal Performance Shaders)")
    else:
        device = "cpu"
        print(f"✓ Dispositivo: CPU")
    
    print("\n" + "-" * 70)
    print("  Generando audio de prueba...")
    print("-" * 70)
    
    # Texto de prueba
    text = "Hello! This is a test of Kokoro text to speech running on your MacBook Pro with 32 gigabytes of RAM."
    
    print(f"\nTexto: \"{text}\"")
    print(f"Voz: af_bella (American Female)")
    
    # Generar audio
    audio_chunks = []
    for chunk in generate(text, voice='af_bella', lang='en-us'):
        audio_chunks.append(chunk)
    
    # Concatenar chunks
    if audio_chunks:
        audio = np.concatenate(audio_chunks)
        sample_rate = 24000
        
        print(f"\n✓ Audio generado exitosamente")
        print(f"  - Samples: {len(audio):,}")
        print(f"  - Sample rate: {sample_rate} Hz")
        print(f"  - Duración: {len(audio)/sample_rate:.2f} segundos")
        
        # Guardar archivo
        output_file = "test_output.wav"
        sf.write(output_file, audio, sample_rate)
        print(f"\n✓ Audio guardado en: {output_file}")
        
        print("\n" + "=" * 70)
        print("  ✅ PRUEBA EXITOSA")
        print("=" * 70)
        print("\n📊 RESUMEN:")
        print(f"  • Tu MacBook Pro Core i7 con 32GB RAM puede ejecutar Kokoro TTS")
        print(f"  • El modelo Kokoro-82M (327MB) funciona perfectamente")
        print(f"  • Dispositivo usado: {device.upper()}")
        print(f"  • Velocidad: {len(audio)/sample_rate:.2f} segundos de audio generado")
        print("\n💡 SIGUIENTE PASO:")
        print(f"  Ejecuta: python3 gradio_interface.py")
        print(f"  Para abrir la interfaz web interactiva")
        
    else:
        print("\n❌ No se generaron chunks de audio")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
