"""LoRA training entry point built on Hugging Face ``Trainer``."""

from __future__ import annotations

from datasets import Dataset
from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

from thor_lora.config import Precision, TrainConfig
from thor_lora.data import IGNORED, load_examples
from thor_lora.model import load_base_model, load_processor, resolve_tokenizer, with_adapter

OPTIMIZER_BY_PRECISION: dict[Precision, str] = {
    Precision.BF16: "adamw_torch_fused",
    Precision.INT8: "paged_adamw_8bit",
    Precision.NF4: "paged_adamw_8bit",
}


def training_arguments(config: TrainConfig) -> TrainingArguments:
    """Construct ``TrainingArguments`` for ``config``.

    Args:
        config: Validated ``TrainConfig``.

    Returns:
        Configured ``TrainingArguments`` with cosine decay and gradient checkpointing.
    """
    return TrainingArguments(
        output_dir=str(config.output_dir / "checkpoints"),
        per_device_train_batch_size=config.batch_size,
        gradient_accumulation_steps=config.gradient_accumulation,
        num_train_epochs=config.epochs,
        learning_rate=config.learning_rate,
        lr_scheduler_type="cosine",
        warmup_steps=0.03,
        optim=OPTIMIZER_BY_PRECISION[config.precision],
        bf16=True,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        logging_steps=5,
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
    )


def train(config: TrainConfig) -> None:
    """Run LoRA fine-tuning on ``config.data_path`` and save ``output_dir/adapter``.

    Args:
        config: Validated ``TrainConfig``.
    """
    processor = load_processor(config.model_id)
    tokenizer = resolve_tokenizer(processor)
    examples = load_examples(config.data_path, tokenizer, config.max_length)
    model = with_adapter(load_base_model(config.model_id, config.precision), config)
    model.print_trainable_parameters()

    trainer = Trainer(
        model=model,
        args=training_arguments(config),
        train_dataset=Dataset.from_list(examples),
        data_collator=DataCollatorForSeq2Seq(tokenizer, label_pad_token_id=IGNORED, padding=True),
    )
    trainer.train()

    adapter_dir = config.output_dir / "adapter"
    model.save_pretrained(str(adapter_dir))
    processor.save_pretrained(str(adapter_dir))
