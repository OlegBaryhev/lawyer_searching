<template>
  <aside
    class="best-settings"
    :style="panelStyle"
  >
    <div class="best-settings__head">
      <h2>Важность параметров</h2>
    </div>
    <label class="best-settings__field">
      <span>Нейросеть</span>
      <strong>{{ neuralWeight }}</strong>
      <input
        :value="neuralWeight"
        type="range"
        min="0"
        max="100"
        step="1"
        @input="onNeural"
      />
    </label>
    <label
      v-for="field in BEST_WEIGHT_FIELDS"
      :key="field.key"
      class="best-settings__field"
    >
      <span>{{ field.label }}</span>
      <strong>{{ modelValue[field.key] }}</strong>
      <input
        :value="modelValue[field.key]"
        type="range"
        min="0"
        max="10"
        step="1"
        @input="onWeight(field.key, $event)"
      />
    </label>
  </aside>
</template>

<script setup lang="ts">
import { BEST_WEIGHT_FIELDS } from '@/utils/best';
import type { BestWeights } from '@/types/lawyer';

const props = defineProps<{
  modelValue: BestWeights;
  neuralWeight: number;
  panelStyle?: Record<string, string>;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: BestWeights];
  'update:neuralWeight': [value: number];
}>();

const onWeight = (key: keyof BestWeights, event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }
  emit('update:modelValue', {
    ...props.modelValue,
    [key]: Number(target.value),
  });
};

const onNeural = (event: Event): void => {
  const { target } = event;
  if (!(target instanceof HTMLInputElement)) {
    return;
  }
  emit('update:neuralWeight', Number(target.value));
};
</script>

<script lang="ts">
export default {
  name: 'BestSettingsPanel',
};
</script>
