"""Fixed Pika H3 Flex reference graph. A fresh graph per call."""


def graph():
    return {
        "119": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"},
        },
        "120": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"},
        },
        "121": {
            "class_type": "VAEDecodeAudio",
            "inputs": {"samples": ["125", 0], "vae": ["120", 0]},
        },
        "122": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["125", 0], "vae": ["119", 0]},
        },
        "123": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "lcm"}},
        "124": {
            "class_type": "ManualSigmas",
            "inputs": {
                "sigmas": "1.0, 0.972973, 0.923077, 0.8, 0.571429, 0.333333, 0.0"
            },
        },
        "125": {
            "class_type": "SamplerCustomAdvanced",
            "inputs": {
                "guider": ["126", 0],
                "latent_image": ["136", 1],
                "noise": ["129", 0],
                "sampler": ["123", 0],
                "sigmas": ["124", 0],
            },
        },
        "126": {
            "class_type": "BasicGuider",
            "inputs": {"conditioning": ["136", 0], "model": ["134", 0]},
        },
        "127": {
            "class_type": "UNETLoader",
            "inputs": {
                "unet_name": "Minimax-h3_Singularity_ref2va_Pruned_v1.3_int8.safetensors",
                "weight_dtype": "default",
            },
        },
        "128": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                "device": "default",
                "type": "minimax",
            },
        },
        "129": {"class_type": "RandomNoise", "inputs": {"noise_seed": 0}},
        "130": {
            "class_type": "CreateVideo",
            "inputs": {
                "fps": 24.0,
                "bit_depth": "auto",
                "color_space": "sRGB",
                "codec": "none",
                "images": ["122", 0],
                "audio": ["121", 0],
            },
        },
        "131": {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "lora_name": "pika_h3_flex_ref2va_v1_bf16.safetensors",
                "model": ["127", 0],
                "strength_model": 1.0,
            },
        },
        "133": {
            "class_type": "H3MemoryOptimization",
            "inputs": {
                "chunk_rows": 4096,
                "embedding_memory_mode": "Auto",
                "fused_qkv": "auto",
                "kitchen_v_memory_mode": "Standard",
                "mlp_memory": "auto",
                "model": ["131", 0],
                "precision_mode": "Auto",
                "preserve_precision": True,
                "qkv_streaming_mode": "Auto",
            },
        },
        "134": {
            "class_type": "ModelAttentionBackend",
            "inputs": {"attention": "comfy kitchen attention", "model": ["133", 0]},
        },
        "136": {
            "class_type": "MiniMaxH3ReferenceToVideo",
            "inputs": {
                "audio_vae": ["120", 0],
                "clip": ["128", 0],
                "height": 704,
                "length": 124,
                "prompt": "",
                "ref_image_size": "match",
                "vae": ["119", 0],
                "width": 1280,
                "ref_images.ref_image_0": ["400", 0],
            },
        },
        "92": {
            "class_type": "SaveVideo",
            "inputs": {
                "codec": "auto",
                "filename_prefix": "video/FolderToFilm/Shot",
                "format": "auto",
                "format.codec": "auto",
                "video": ["130", 0],
            },
        },
        "400": {"class_type": "LoadImage", "inputs": {"image": "A.png"}},
    }
