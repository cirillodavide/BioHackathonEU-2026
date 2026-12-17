#!/bin/bash
# Step 22 (gender) and step 23 (final table) on one MareNostrum 5 GPU node, as in November:
# a vLLM server with the model on the node's 4 GPUs, and prenomen asking it.
#
# Before (once, from a machine with internet: MN5 compute nodes have none):
#   - steps 01-21 done (or their cache/ copied), results/ in this folder
#   - the model weights in $MODEL_DIR   (e.g. huggingface-cli download Qwen/Qwen3.6-27B-FP8)
#   - prenomen's dictionaries in $PRENOMEN_DICT_DIR   (prenomen-dicts get all)
#   - two Python environments: $VLLM_ENV with vllm, $PIPE_ENV with config/requirements.txt
#     and config/requirements_gender.txt
#   - config/config.yaml: gender.backend: hpc
# Fill in the four lines marked FILL, then, from elixir_papers_authors/:
#   sbatch scripts/mn5/gender.sbatch
#
#SBATCH --job-name=p29-gender
#SBATCH --account=FILL_ACCOUNT
#SBATCH --qos=FILL_QOS                 # an accelerated-partition QOS (acc_...)
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:4
#SBATCH --cpus-per-task=80
#SBATCH --time=04:00:00
#SBATCH --output=logs/mn5_gender_%j.out

set -euo pipefail
MODEL_DIR=${MODEL_DIR:-FILL_PATH_TO/Qwen3.6-27B-FP8}
PRENOMEN_DICT_DIR=${PRENOMEN_DICT_DIR:-FILL_PATH_TO/prenomen_dictionaries}
VLLM_ENV=${VLLM_ENV:-$HOME/envs/vllm}
PIPE_ENV=${PIPE_ENV:-$HOME/envs/p29}
export PRENOMEN_DICT_DIR HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PORT=8000

# 1. The model server (November: one server, data parallel over the 4 GPUs). It is served
#    under the name config.yaml gives (gender.backends.hpc.model).
MODEL_NAME=$("$PIPE_ENV/bin/python" -c "import yaml; print(yaml.safe_load(open('config/config.yaml'))['gender']['backends']['hpc']['model'])")
"$VLLM_ENV/bin/vllm" serve "$MODEL_DIR" --served-model-name "$MODEL_NAME" \
    --data-parallel-size 4 --port $PORT > "logs/mn5_vllm_${SLURM_JOB_ID}.out" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT

# 2. Wait until it answers (loading a 27B model takes minutes)
for i in $(seq 1 120); do
    if curl -sf "http://localhost:$PORT/v1/models" > /dev/null; then break; fi
    if ! kill -0 $SERVER 2>/dev/null; then echo "vLLM stopped: see logs/mn5_vllm_${SLURM_JOB_ID}.out"; exit 1; fi
    sleep 15
done
curl -sf "http://localhost:$PORT/v1/models" > /dev/null || { echo "vLLM did not start in 30 min"; exit 1; }

# 3. Gender and the final table (the step resumes if the job is cut: submit it again)
export GENDER_BASE_URL="http://localhost:$PORT/v1"
"$PIPE_ENV/bin/python" scripts/run_pipeline.py --from 22 --to 23
