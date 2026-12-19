<script setup lang="ts">
import type {
  ActivationResponse,
  EvaluationResult,
  InputKey,
  InputValues,
  ScenarioPreset,
  TierMeta,
} from '~/types/api'

const { meta, pending: metaPending, error: metaError, load: loadMeta } = useFisMeta()
const inputs = useSharedInputs()
const { apiFetch } = useApi()

useHead({ title: 'Flood risk advisor · MyFloodGuard' })

const selectedScenarioId = ref('')
const evaluating = ref(false)
const result = ref<EvaluationResult | null>(null)
const resultInputs = ref<InputValues | null>(null)
const errorMessage = ref<string | null>(null)
const fieldErrors = ref<Record<string, string>>({})

const activation = ref<ActivationResponse | null>(null)
const activationPending = ref(false)
const activationError = ref<string | null>(null)
let activationSeq = 0

const tiers = computed<TierMeta[]>(() => meta.value?.tiers ?? [])

const fieldErrorMessages = computed<Record<string, string>>(() => {
  const labels = new Map<string, string>(
    (meta.value?.inputs ?? []).map((input) => [input.key, input.label]),
  )
  return Object.fromEntries(
    Object.entries(fieldErrors.value).map(([field, message]) => [
      field,
      formatFieldError(message, field, labels.get(field)),
    ]),
  )
})

const pageMeta = computed(() => {
  const current = meta.value
  if (!current) return []
  return [
    { label: 'Rules', value: String(current.rule_count) },
    { label: 'Inference', value: current.inference },
    { label: 'Resolution', value: String(current.resolution) },
    {
      label: 'Effective span',
      value: `${current.effective_score_range.min}–${current.effective_score_range.max}`,
    },
  ]
})

const selectedScenario = computed<ScenarioPreset | null>(
  () =>
    meta.value?.scenarios.find(
      (scenario) => scenario.id === selectedScenarioId.value,
    ) ?? null,
)

const isStale = computed(() => {
  if (!result.value || !resultInputs.value) return false
  return (Object.keys(inputs.value) as InputKey[]).some(
    (key) => inputs.value[key] !== resultInputs.value![key],
  )
})

const scenarioMatch = computed<boolean | null>(() => {
  const scenario = selectedScenario.value
  if (!scenario || !result.value) return null
  return scenario.expected_tier === result.value.tier
})

function updateInput(key: InputKey, value: number) {
  if (inputs.value[key] === value) return
  inputs.value[key] = value
  // Manual edits no longer represent the loaded preset.
  selectedScenarioId.value = ''
  delete fieldErrors.value[key]
}

async function evaluate() {
  if (!meta.value) return
  evaluating.value = true
  errorMessage.value = null
  fieldErrors.value = {}
  const payload: InputValues = { ...inputs.value }

  try {
    const evaluated = await apiFetch<EvaluationResult>('/api/evaluate', {
      method: 'POST',
      body: payload,
    })
    result.value = evaluated
    resultInputs.value = payload

    // Fetch the explanation after the main result without blocking it.
    activation.value = null
    activationError.value = null
    const seq = ++activationSeq
    activationPending.value = true
    void apiFetch<ActivationResponse>('/api/fis/activation', {
      method: 'POST',
      body: payload,
    })
      .then((data) => {
        if (seq === activationSeq) activation.value = data
      })
      .catch((err) => {
        if (seq === activationSeq) {
          activationError.value = parseApiError(err).message
        }
      })
      .finally(() => {
        if (seq === activationSeq) activationPending.value = false
      })
  } catch (err) {
    const parsed = parseApiError(err)
    fieldErrors.value = parsed.fields
    errorMessage.value = hasFieldErrors(parsed) ? null : parsed.message
  } finally {
    evaluating.value = false
  }
}

function onScenarioChange(event: Event) {
  const id = (event.target as HTMLSelectElement).value
  selectedScenarioId.value = id
  const scenario = meta.value?.scenarios.find((item) => item.id === id)
  if (!scenario) return
  inputs.value = {
    rainfall_intensity: scenario.rainfall_intensity,
    cumulative_rain: scenario.cumulative_rain,
    water_level: scenario.water_level,
  }
  void evaluate()
}

async function retryConnection() {
  const loaded = await loadMeta(true)
  if (loaded) await evaluate()
}

onMounted(async () => {
  const loaded = await loadMeta()
  if (!loaded) return
  // Start on the calibrated "Moderate rain, critical drains" scenario so the
  // page opens with a complete, representative result.
  const preferred = loaded.scenarios.find(
    (scenario) => scenario.id === 'moderate-rain-critical',
  )
  if (preferred) {
    inputs.value = {
      rainfall_intensity: preferred.rainfall_intensity,
      cumulative_rain: preferred.cumulative_rain,
      water_level: preferred.water_level,
    }
    selectedScenarioId.value = preferred.id
  }
  await evaluate()
})
</script>

<template>
  <div class="container">
    <PageHeader
      title="Flood risk advisor"
      lead="Enter rainfall and water-level readings to get a flood risk score, risk tier and advice from the fuzzy model."
      :meta="pageMeta"
    />

    <StatePanel v-if="!meta && metaPending" loading>
      Connecting to the fuzzy engine…
    </StatePanel>

    <StatePanel
      v-else-if="!meta && metaError"
      tone="error"
      title="Backend not reachable"
    >
      <p>{{ metaError }}</p>
      <p>
        Start the API from the project root:
        <code>uvicorn backend.app.main:app --port 8020</code>
      </p>
      <template #actions>
        <button type="button" class="btn btn-secondary" @click="retryConnection">
          Try again
        </button>
      </template>
    </StatePanel>

    <template v-else-if="meta">
      <div class="advisor-grid">
        <section class="panel readings-panel" aria-labelledby="readings-title">
          <h2 id="readings-title" class="panel-title">Readings</h2>

          <div class="scenario-field">
            <label class="field-label" for="scenario-select">
              Calibrated scenario
            </label>
            <select
              id="scenario-select"
              class="select"
              :value="selectedScenarioId"
              aria-describedby="scenario-hint"
              @change="onScenarioChange"
            >
              <option value="">Choose a preset…</option>
              <option
                v-for="scenario in meta.scenarios"
                :key="scenario.id"
                :value="scenario.id"
              >
                {{ scenario.name }} ({{ scenario.expected_tier }})
              </option>
            </select>
            <p id="scenario-hint" class="hint">
              Presets are calibration test cases with a known expected tier.
            </p>
          </div>

          <div class="input-fields">
            <NumberSliderInput
              v-for="input in meta.inputs"
              :key="input.key"
              :model-value="inputs[input.key]"
              :label="input.label"
              :unit="input.unit"
              :min="input.min"
              :max="input.max"
              :step="input.step"
              :description="input.description"
              :error="fieldErrorMessages[input.key] || null"
              @update:model-value="
                (value: number) => updateInput(input.key, value)
              "
              @submit="evaluate"
            />
          </div>

          <div v-if="errorMessage" class="notice notice-error" role="alert">
            {{ errorMessage }}
          </div>

          <div class="actions">
            <button
              type="button"
              class="btn btn-primary"
              :disabled="evaluating"
              @click="evaluate"
            >
              <span v-if="evaluating" class="spinner" aria-hidden="true" />
              {{
                evaluating
                  ? 'Calculating…'
                  : result
                    ? 'Recalculate'
                    : 'Calculate risk'
              }}
            </button>
          </div>
        </section>

        <section
          class="result-column"
          :class="{ 'is-stale': isStale }"
          aria-label="Advisory result"
        >
          <p
            v-if="isStale"
            class="notice notice-warn stale-banner"
            role="status"
          >
            Showing the previous result. Recalculate to update the score and
            fired rules.
          </p>

          <div v-if="!result && !evaluating" class="panel result-empty">
            <p class="hint">
              Set the three readings and select <strong>Calculate risk</strong>,
              or load a calibrated scenario.
            </p>
          </div>

          <StatePanel v-else-if="!result && evaluating" loading>
            Running the fuzzy model…
          </StatePanel>

          <template v-else-if="result">
            <div class="panel result-panel" aria-live="polite">
              <ResultSummary :result="result" :tiers="tiers" scale />

              <div class="result-foot">
                <p
                  v-if="selectedScenario && scenarioMatch !== null"
                  class="scenario-note"
                  :class="scenarioMatch ? 'is-match' : 'is-miss'"
                >
                  <template v-if="scenarioMatch">
                    Matches the calibrated expectation for
                    “{{ selectedScenario.name }}”
                    ({{ selectedScenario.expected_tier }}).
                  </template>
                  <template v-else>
                    Expected {{ selectedScenario.expected_tier }} for
                    “{{ selectedScenario.name }}”, got {{ result.tier }}.
                  </template>
                </p>
                <NuxtLink to="/fis" class="link explain-link">
                  See how the score is computed
                </NuxtLink>
              </div>
            </div>

            <div class="panel why-panel">
              <div class="panel-head">
                <h2 class="panel-title">Why this score?</h2>
                <p class="hint">
                  Membership degrees and the rules that fire for these readings.
                </p>
              </div>

              <div v-if="activationPending" class="inline-loading">
                <span class="spinner" aria-hidden="true" />
                Computing rule activation…
              </div>
              <template v-else-if="activation">
                <div class="degree-grid">
                  <DegreeBars
                    v-for="input in meta.inputs"
                    :key="input.key"
                    :title="input.label"
                    :unit="input.unit"
                    :degrees="activation.memberships[input.key]"
                  />
                </div>
                <FiringRulesTable :rules="activation.rules" :limit="8" />
              </template>
              <div v-else-if="activationError" class="notice notice-warn">
                {{ activationError }}
              </div>
            </div>
          </template>
        </section>
      </div>

      <p class="footnote">{{ meta.disclaimer }}</p>
    </template>
  </div>
</template>

<style scoped>
.advisor-grid {
  display: grid;
  grid-template-columns: minmax(340px, 400px) minmax(0, 1fr);
  gap: 24px;
  align-items: start;
}

.readings-panel {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.scenario-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.input-fields {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
}

.actions .btn {
  min-width: 160px;
}

.result-column {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.stale-banner {
  margin: 0;
}

.result-column.is-stale .panel {
  border-color: #c9ad62;
}

.result-empty {
  display: flex;
  align-items: center;
  min-height: 160px;
}

.result-panel {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.result-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px 24px;
  padding-top: 14px;
  border-top: 1px solid var(--rule);
}

.scenario-note {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.45;
}

.scenario-note.is-match {
  color: #1e5737;
}

.scenario-note.is-miss {
  color: #7e261d;
}

.explain-link {
  font-size: 13px;
  white-space: nowrap;
}

.why-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

@media (max-width: 920px) {
  .advisor-grid {
    grid-template-columns: 1fr;
  }
}
</style>
