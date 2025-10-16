"""
LLaMA 2 QLoRA Fine-tuning Script for Bentong Ginger RAG Corpus
Fine-tunes LLaMA 2 13B with QLoRA on the Bentong ginger corpus
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml
import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForCausalLM, 
    BitsAndBytesConfig,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from datasets import Dataset
import wandb

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/llama2_fine_tuning.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class LLaMA2FineTuner:
    """Fine-tune LLaMA 2 13B with QLoRA on Bentong ginger corpus"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize LLaMA 2 fine-tuner"""
        self.config_path = Path(config_path)
        self.load_config()
        
        # Set up device
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {self.device}")
        
        # Initialize model and tokenizer
        self.model = None
        self.tokenizer = None
        self.peft_model = None
        
        # Initialize wandb if API key is available
        if os.getenv('WANDB_API_KEY'):
            wandb.init(project="bentong-ginger-llama2")
    
    def load_config(self):
        """Load configuration"""
        try:
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def setup_quantization(self) -> BitsAndBytesConfig:
        """Set up 4-bit quantization configuration"""
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
        return quantization_config
    
    def load_model_and_tokenizer(self):
        """Load LLaMA 2 model and tokenizer with quantization"""
        model_name = self.settings['embeddings']['llama2']['model']
        
        try:
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True,
                use_auth_token=os.getenv('HUGGINGFACE_TOKEN')
            )
            
            # Add padding token if not present
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load model with quantization
            quantization_config = self.setup_quantization()
            
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                quantization_config=quantization_config,
                device_map="auto",
                trust_remote_code=True,
                use_auth_token=os.getenv('HUGGINGFACE_TOKEN')
            )
            
            logger.info(f"Loaded model: {model_name}")
            logger.info(f"Model device map: {self.model.hf_device_map}")
            
        except Exception as e:
            logger.error(f"Error loading model and tokenizer: {e}")
            raise
    
    def setup_qlora(self):
        """Set up QLoRA configuration"""
        lora_config = LoraConfig(
            r=16,  # Rank
            lora_alpha=32,  # Scaling parameter
            target_modules=["q_proj", "v_proj", "k_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            lora_dropout=0.1,
            bias="none",
            task_type="CAUSAL_LM",
        )
        
        # Prepare model for training
        self.model = prepare_model_for_kbit_training(self.model)
        self.peft_model = get_peft_model(self.model, lora_config)
        
        # Print trainable parameters
        trainable_params = sum(p.numel() for p in self.peft_model.parameters() if p.requires_grad)
        total_params = sum(p.numel() for p in self.peft_model.parameters())
        
        logger.info(f"Trainable parameters: {trainable_params:,}")
        logger.info(f"Total parameters: {total_params:,}")
        logger.info(f"Trainable %: {100 * trainable_params / total_params:.2f}")
    
    def load_training_data(self, chunks_file: Path = Path("corpus/chunks.jsonl")) -> Dataset:
        """
        Load and prepare training data from chunks
        
        Args:
            chunks_file: Path to chunks JSONL file
            
        Returns:
            Dataset for training
        """
        if not chunks_file.exists():
            logger.error(f"Chunks file not found: {chunks_file}")
            raise FileNotFoundError(f"Chunks file not found: {chunks_file}")
        
        # Load chunks
        chunks = []
        with open(chunks_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    chunk = json.loads(line)
                    chunks.append(chunk)
        
        logger.info(f"Loaded {len(chunks)} chunks for training")
        
        # Create training examples
        training_examples = []
        
        for chunk in chunks:
            # Create instruction-following format
            text = f"### Instruction:\nAnalyze the following text about Bentong ginger research:\n\n### Input:\n{chunk['text']}\n\n### Response:\nThis text discusses {chunk.get('section', 'research')} related to Bentong ginger (Zingiber officinale)."
            
            training_examples.append({
                "text": text,
                "source_id": chunk.get('source_id', ''),
                "quality_score": chunk.get('quality_score', 0)
            })
        
        # Filter by quality score (only high-quality examples)
        high_quality_examples = [
            ex for ex in training_examples 
            if ex['quality_score'] >= 2
        ]
        
        logger.info(f"Using {len(high_quality_examples)} high-quality examples for training")
        
        # Create dataset
        dataset = Dataset.from_list(high_quality_examples)
        
        return dataset
    
    def tokenize_dataset(self, dataset: Dataset) -> Dataset:
        """
        Tokenize the dataset
        
        Args:
            dataset: Raw dataset
            
        Returns:
            Tokenized dataset
        """
        def tokenize_function(examples):
            return self.tokenizer(
                examples["text"],
                truncation=True,
                padding=True,
                max_length=512,  # Adjust based on your needs
                return_tensors="pt"
            )
        
        tokenized_dataset = dataset.map(
            tokenize_function,
            batched=True,
            remove_columns=dataset.column_names
        )
        
        return tokenized_dataset
    
    def setup_training_arguments(self) -> TrainingArguments:
        """Set up training arguments"""
        training_args = TrainingArguments(
            output_dir="./llama2_fine_tuned",
            per_device_train_batch_size=1,  # Small batch size for 13B model
            gradient_accumulation_steps=8,   # Accumulate gradients
            num_train_epochs=3,
            learning_rate=2e-4,
            fp16=True,
            logging_dir="./logs",
            logging_steps=10,
            save_strategy="epoch",
            evaluation_strategy="no",  # No evaluation for now
            save_total_limit=2,
            load_best_model_at_end=False,
            report_to="wandb" if os.getenv('WANDB_API_KEY') else None,
            run_name="bentong-ginger-llama2-qlora",
            warmup_steps=100,
            weight_decay=0.01,
            lr_scheduler_type="cosine",
        )
        
        return training_args
    
    def train_model(self, dataset: Dataset):
        """
        Train the model
        
        Args:
            dataset: Training dataset
        """
        # Tokenize dataset
        tokenized_dataset = self.tokenize_dataset(dataset)
        
        # Set up training arguments
        training_args = self.setup_training_arguments()
        
        # Data collator
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,  # Causal language modeling
        )
        
        # Create trainer
        trainer = Trainer(
            model=self.peft_model,
            args=training_args,
            train_dataset=tokenized_dataset,
            data_collator=data_collator,
            tokenizer=self.tokenizer,
        )
        
        # Train
        logger.info("Starting training...")
        trainer.train()
        
        # Save model
        trainer.save_model()
        self.tokenizer.save_pretrained(training_args.output_dir)
        
        logger.info(f"Model saved to {training_args.output_dir}")
    
    def generate_response(self, prompt: str, max_length: int = 256) -> str:
        """
        Generate response using fine-tuned model
        
        Args:
            prompt: Input prompt
            max_length: Maximum response length
            
        Returns:
            Generated response
        """
        if self.peft_model is None:
            logger.error("Model not loaded. Please load model first.")
            return ""
        
        # Format prompt
        formatted_prompt = f"### Instruction:\n{prompt}\n\n### Response:\n"
        
        # Tokenize
        inputs = self.tokenizer(
            formatted_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512
        ).to(self.device)
        
        # Generate
        with torch.no_grad():
            outputs = self.peft_model.generate(
                **inputs,
                max_new_tokens=max_length,
                temperature=0.7,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        # Decode response
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Extract only the response part
        if "### Response:" in response:
            response = response.split("### Response:")[-1].strip()
        
        return response
    
    def test_model(self, test_prompts: List[str]):
        """
        Test the fine-tuned model with sample prompts
        
        Args:
            test_prompts: List of test prompts
        """
        logger.info("Testing fine-tuned model...")
        
        for i, prompt in enumerate(test_prompts, 1):
            logger.info(f"\nTest {i}: {prompt}")
            response = self.generate_response(prompt)
            logger.info(f"Response: {response}")
            print(f"\nTest {i}: {prompt}")
            print(f"Response: {response}\n")


def main():
    """Main execution function"""
    logger.info("Starting LLaMA 2 QLoRA fine-tuning")
    
    try:
        # Initialize fine-tuner
        fine_tuner = LLaMA2FineTuner()
        
        # Load model and tokenizer
        fine_tuner.load_model_and_tokenizer()
        
        # Set up QLoRA
        fine_tuner.setup_qlora()
        
        # Load training data
        dataset = fine_tuner.load_training_data()
        
        # Train model
        fine_tuner.train_model(dataset)
        
        # Test model
        test_prompts = [
            "What are the effects of gamma irradiation on Bentong ginger?",
            "Describe the bioactive compounds found in Bentong ginger",
            "What is the agronomic performance of Bentong ginger in Malaysia?"
        ]
        
        fine_tuner.test_model(test_prompts)
        
        logger.info("LLaMA 2 fine-tuning completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
