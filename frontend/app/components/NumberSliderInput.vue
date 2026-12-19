<script setup lang="ts">
import { useId } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: number
    label: string
    unit: string
    min: number
    max: number
    step?: number
    description?: string
    error?: string | null
  }>(),
  {
    step: 1,
    description: '',
    error: null,
  },
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: number): void
  (event: 'submit'): void
}>()

const uid = useId()
const sliderId = `${uid}-slider`
const descId = `${uid}-desc`
const errorId = `${uid}-error`

const raw = ref(String(props.modelValue))

watch(
  () => props.modelValue,
  (value) => {
    if (Number(raw.value) !== value || raw.value.trim() === '') {
      raw.value = String(value)
    }
  },
)

const fillPercent = computed(() => {
  if (props.max <= props.min) return 0
  const clamped = Math.min(props.max, Math.max(props.min, props.modelValue))
  return ((clamped - props.min) / (props.max - props.min)) * 100
})

const describedBy = computed(() => {
  const ids: string[] = []
  if (props.description) ids.push(descId)
  if (props.error) ids.push(errorId)
  return ids.length ? ids.join(' ') : undefined
})

function onNumberInput(event: Event) {
  const text = (event.target as HTMLInputElement).value
  raw.value = text
  const parsed = Number(text)
  if (text.trim() !== '' && Number.isFinite(parsed)) {
    emit('update:modelValue', parsed)
  }
}

function onNumberBlur() {
  const parsed = Number(raw.value)
  if (raw.value.trim() === '' || !Number.isFinite(parsed)) {
    raw.value = String(props.modelValue)
  }
}

function onNumberEnter(event: KeyboardEvent) {
  const parsed = Number(raw.value)
  const valid = raw.value.trim() !== '' && Number.isFinite(parsed)
  if (valid) {
    if (parsed !== props.modelValue) emit('update:modelValue', parsed)
    emit('submit')
  } else {
    raw.value = String(props.modelValue)
  }
  ;(event.target as HTMLInputElement).blur()
}

function onSliderInput(event: Event) {
  const parsed = Number((event.target as HTMLInputElement).value)
  if (Number.isFinite(parsed)) {
    raw.value = String(parsed)
    emit('update:modelValue', parsed)
  }
}
</script>

<template>
  <div class="field" :class="{ invalid: !!error }">
    <div class="field-head">
      <label class="field-label" :for="sliderId">{{ label }}</label>
      <span class="field-range mono">{{ min }}–{{ max }} {{ unit }}</span>
    </div>

    <div class="field-controls">
      <input
        :id="sliderId"
        class="slider"
        type="range"
        :min="min"
        :max="max"
        :step="step"
        :value="modelValue"
        :aria-describedby="describedBy"
        :aria-valuetext="`${modelValue} ${unit}`"
        :style="{ '--fill': `${fillPercent}%` }"
        @input="onSliderInput"
      />
      <div class="number-wrap">
        <input
          class="number-input"
          type="number"
          inputmode="decimal"
          step="any"
          :min="min"
          :max="max"
          :value="raw"
          :aria-label="`${label} in ${unit}`"
          :aria-describedby="describedBy"
          :aria-invalid="error ? 'true' : undefined"
          @input="onNumberInput"
          @blur="onNumberBlur"
          @keydown.enter.prevent="onNumberEnter"
        />
        <span class="unit mono">{{ unit }}</span>
      </div>
    </div>

    <p v-if="description" :id="descId" class="hint">{{ description }}</p>
    <p v-if="error" :id="errorId" class="field-error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}

.field-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}

.field-label {
  font-size: 13.5px;
}

.field-range {
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
}

.field-controls {
  display: flex;
  align-items: center;
  gap: 14px;
}

.slider {
  --fill: 0%;
  flex: 1;
  min-width: 0;
  height: 30px;
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
}

.slider::-webkit-slider-runnable-track {
  width: 100%;
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(
    to right,
    var(--accent) var(--fill),
    var(--rule) var(--fill)
  );
}

.slider::-webkit-slider-thumb {
  box-sizing: border-box;
  width: 16px;
  height: 16px;
  margin-top: -6px;
  border: 2px solid var(--accent);
  border-radius: 50%;
  background: var(--surface);
  appearance: none;
  -webkit-appearance: none;
  cursor: grab;
}

.slider::-moz-range-track {
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(
    to right,
    var(--accent) var(--fill),
    var(--rule) var(--fill)
  );
}

.slider::-moz-range-thumb {
  box-sizing: border-box;
  width: 16px;
  height: 16px;
  border: 2px solid var(--accent);
  border-radius: 50%;
  background: var(--surface);
  cursor: grab;
}

.slider:focus-visible {
  border-radius: 4px;
  outline-offset: 2px;
}

@media (pointer: coarse) {
  .slider::-webkit-slider-thumb {
    width: 18px;
    height: 18px;
    margin-top: -7px;
  }

  .slider::-moz-range-thumb {
    width: 18px;
    height: 18px;
  }
}

.number-wrap {
  display: flex;
  flex: none;
  align-items: center;
  gap: 5px;
  padding: 5px 8px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  transition: border-color 0.12s ease, box-shadow 0.12s ease;
}

.number-wrap:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-soft);
}

.number-input {
  width: 54px;
  border: none;
  background: transparent;
  outline: none;
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  text-align: right;
  appearance: textfield;
  -moz-appearance: textfield;
}

.number-input::-webkit-outer-spin-button,
.number-input::-webkit-inner-spin-button {
  margin: 0;
  appearance: none;
  -webkit-appearance: none;
}

.number-input:focus-visible {
  outline: none;
}

.unit {
  color: var(--muted);
  font-size: 10.5px;
  white-space: nowrap;
}

.field-error {
  color: var(--danger);
  font-size: 12.5px;
  font-weight: 500;
}

.invalid .number-wrap {
  border-color: var(--danger);
}
</style>
