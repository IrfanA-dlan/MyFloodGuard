<script setup lang="ts">
import type {
  ActivationResponse,
  InputKey,
  InputValues,
  MembershipVariable,
  MembershipsResponse,
  RulesResponse,
  SurfaceResponse,
  TierMeta,
} from '~/types/api'

const { meta, error: metaError, load: loadMeta } = useFisMeta()
const { apiFetch } = useApi()
const sharedInputs = useSharedInputs()

useHead({ title: 'How the fuzzy system works · MyFloodGuard' })

const loading = ref(true)
const loadError = ref<string | null>(null)
const memberships = ref<MembershipsResponse | null>(null)
const rules = ref<RulesResponse | null>(null)
const surfaces = ref<SurfaceResponse | null>(null)
const surfaceError = ref<string | null>(null)

const selectedVariableKey = ref('rainfall_intensity')

const activationInputs = reactive<InputValues>({ ...sharedInputs.value })
const activation = ref<ActivationResponse | null>(null)
const activationPending = ref(false)
const activationError = ref<string | null>(null)
const activationFieldErrors = ref<Record<string, string>>({})

let activationSeq = 0
let debounceTimer: ReturnType<typeof setTimeout> | undefined

const inputMetas = computed(() => meta.value?.inputs ?? [])
const tiers = computed<TierMeta[]>(() => meta.value?.tiers ?? [])
const variableOrder = computed(() =>
  Object.keys(memberships.value?.variables ?? {}),
)
const variableTabs = computed(() =>
  variableOrder.value.map((key) => ({
    value: key,
    label: memberships.value?.variables[key]?.label ?? key,
  })),
)
const selectedVariable = computed<MembershipVariable | null>(
  () => memberships.value?.variables[selectedVariableKey.value] ?? null,
)

const sections = [
  { id: 'memberships', label: 'Membership functions' },
  { id: 'rules', label: 'Rule base' },
  { id: 'activation', label: 'Activation explorer' },
  { id: 'surface', label: 'Control surface' },
]

const pipelineSteps = computed(() => [
  'Three readings',
  'Fuzzify',
  meta.value ? `${meta.value.rule_count} min-AND rules` : 'Rule base',
  'Max aggregation',
  'Centroid',
  'Score and tier',
])

const activationFieldMessages = computed<Record<string, string>>(() => {
  const labels = new Map<string, string>(
    inputMetas.value.map((input) => [input.key, input.label]),
  )
  return Object.fromEntries(
    Object.entries(activationFieldErrors.value).map(([field, message]) => [
      field,
      formatFieldError(message, field, labels.get(field)),
    ]),
  )
})

const liveSummary = computed(() => {
  const current = activation.value
  if (!current) return ''
  const result = current.result
  const activeCount = current.rules.filter(
    (rule) => rule.firing_strength > 0,
  ).length
  return `Risk score ${formatScore(result.score)} out of 100, tier ${result.tier}. ${result.advisory} ${activeCount} rule${activeCount === 1 ? '' : 's'} active.`
})

function termColor(termName: string, variable: MembershipVariable): string {
  if (variable.role === 'output') return riskTermColor(termName)
  const index = variable.term_names.indexOf(termName)
  return inputTermColor(Math.max(index, 0), variable.term_names.length)
}

function setActivationInput(key: InputKey, value: number) {
  if (activationInputs[key] === value) return
  activationInputs[key] = value
  delete activationFieldErrors.value[key]
}

async function runActivation() {
  if (!meta.value) return
  const seq = ++activationSeq
  activationPending.value = true
  activationError.value = null
  activationFieldErrors.value = {}
  const payload: InputValues = { ...activationInputs }
  try {
    const data = await apiFetch<ActivationResponse>('/api/fis/activation', {
      method: 'POST',
      body: payload,
    })
    if (seq !== activationSeq) return
    activation.value = data
  } catch (err) {
    if (seq !== activationSeq) return
    const parsed = parseApiError(err)
    activationFieldErrors.value = parsed.fields
    activationError.value = hasFieldErrors(parsed)
      ? 'Check the highlighted inputs.'
      : parsed.message
  } finally {
    if (seq === activationSeq) activationPending.value = false
  }
}

function scheduleActivation() {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    void runActivation()
  }, 220)
}

watch(activationInputs, () => scheduleActivation())

async function loadAll() {
  loading.value = true
  loadError.value = null
  surfaceError.value = null
  try {
    const loadedMeta = await loadMeta()
    if (!loadedMeta) {
      loadError.value = metaError.value || 'Could not load the model metadata.'
      return
    }
    const [membershipData, ruleData] = await Promise.all([
      apiFetch<MembershipsResponse>('/api/fis/memberships', {
        query: { points: 201 },
      }),
      apiFetch<RulesResponse>('/api/fis/rules'),
    ])
    memberships.value = membershipData
    rules.value = ruleData
    await runActivation()
    // The control-surface cache is optional for the rest of the page.
    apiFetch<SurfaceResponse>('/api/fis/surface')
      .then((data) => {
        surfaces.value = data
      })
      .catch((err) => {
        surfaceError.value = parseApiError(err).message
      })
  } catch (err) {
    loadError.value = parseApiError(err).message
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  void loadAll()
})

onBeforeUnmount(() => {
  if (debounceTimer) clearTimeout(debounceTimer)
})
</script>

<template>
  <div class="container">
    <PageHeader
      title="How the fuzzy system works"
      lead="Three readings pass through fuzzification, rule evaluation, max aggregation and centroid defuzzification to produce one risk score. Every chart below is read from the model through the API."
    >
      <ol class="pipeline" aria-label="Inference pipeline">
        <li v-for="step in pipelineSteps" :key="step">{{ step }}</li>
      </ol>
      <nav class="section-nav" aria-label="On this page">
        <a
          v-for="(section, index) in sections"
          :key="section.id"
          :href="`#${section.id}`"
        >
          <span class="mono">{{ String(index + 1).padStart(2, '0') }}</span>
          {{ section.label }}
        </a>
      </nav>
    </PageHeader>

    <StatePanel v-if="loading" loading>
      Loading the fuzzy system data…
    </StatePanel>

    <StatePanel
      v-else-if="loadError"
      tone="error"
      title="Could not load the fuzzy system data"
    >
      <p>{{ loadError }}</p>
      <template #actions>
        <button type="button" class="btn btn-secondary" @click="loadAll">
          Try again
        </button>
      </template>
    </StatePanel>

    <template v-else>
      <!-- Membership functions -->
      <section id="memberships" class="section" aria-labelledby="mf-title">
        <div class="section-head">
          <h2 id="mf-title">
            <span class="section-num mono">01</span>
            Membership functions
          </h2>
          <p class="section-note">
            Each reading belongs to overlapping terms with membership from 0 to
            1. Trapezoid cores tile each universe, so every input value is fully
            true for at least one term.
          </p>
        </div>

        <div class="panel membership-panel">
          <UnderlineTabs
            v-model="selectedVariableKey"
            :items="variableTabs"
            label="Fuzzy variable"
            controls="membership-panel"
          />

          <div
            v-if="selectedVariable"
            id="membership-panel"
            role="tabpanel"
            class="membership-body"
            :aria-label="`${selectedVariable.label} membership functions`"
          >
            <div class="membership-grid">
              <MembershipChart :variable="selectedVariable" />
              <div class="membership-side">
                <p class="membership-desc">{{ selectedVariable.description }}</p>
                <div class="table-wrap">
                  <table class="data-table breakpoint-table">
                    <thead>
                      <tr>
                        <th scope="col">Term</th>
                        <th scope="col">Type</th>
                        <th scope="col">Breakpoints</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr
                        v-for="term in selectedVariable.terms"
                        :key="term.name"
                      >
                        <td>
                          <span
                            class="term-swatch"
                            :style="{
                              backgroundColor: termColor(
                                term.name,
                                selectedVariable,
                              ),
                            }"
                            aria-hidden="true"
                          />
                          {{ formatTerm(term.name) }}
                        </td>
                        <td class="mono">{{ term.kind }}</td>
                        <td class="mono">[{{ term.params.join(', ') }}]</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Rule base -->
      <section id="rules" class="section" aria-labelledby="rules-title">
        <div class="section-head">
          <h2 id="rules-title">
            <span class="section-num mono">02</span>
            Rule base
          </h2>
          <p class="section-note">
            {{ rules?.count ?? 0 }} rules: each row combines one rainfall term,
            one 3-hour rainfall term and one water-level term (AND, minimum) to
            assign a risk term.
          </p>
        </div>
        <div v-if="rules" class="panel">
          <RuleMatrix :rules="rules.rules" />
        </div>
      </section>

      <!-- Activation explorer -->
      <section id="activation" class="section" aria-labelledby="activation-title">
        <div class="section-head">
          <h2 id="activation-title">
            <span class="section-num mono">03</span>
            Rule activation explorer
          </h2>
          <p class="section-note">
            Adjust the readings to see active terms, how strongly each rule
            fires and the aggregated output whose centroid is the risk score.
          </p>
        </div>

        <p class="visually-hidden" role="status">{{ liveSummary }}</p>

        <div class="panel activation-panel">
          <div class="activation-inputs">
            <NumberSliderInput
              v-for="input in inputMetas"
              :key="input.key"
              :model-value="activationInputs[input.key]"
              :label="input.label"
              :unit="input.unit"
              :min="input.min"
              :max="input.max"
              :step="input.step"
              :description="input.description"
              :error="activationFieldMessages[input.key] || null"
              @update:model-value="
                (value: number) => setActivationInput(input.key, value)
              "
            />
          </div>

          <div
            v-if="activationError"
            class="notice notice-error"
            role="alert"
          >
            {{ activationError }}
          </div>

          <div class="activation-output">
            <div v-if="activationPending && !activation" class="inline-loading">
              <span class="spinner" aria-hidden="true" />
              Computing activation…
            </div>

            <template v-else-if="activation">
              <ResultSummary
                :result="activation.result"
                :tiers="tiers"
                compact
                :pending="activationPending"
              />

              <div>
                <h3 class="block-title">Membership degrees</h3>
                <div class="degree-grid">
                  <DegreeBars
                    v-for="input in inputMetas"
                    :key="input.key"
                    :title="input.label"
                    :unit="input.unit"
                    :degrees="activation.memberships[input.key]"
                  />
                </div>
              </div>

              <div>
                <h3 class="block-title">Aggregated output set</h3>
                <ActivationOutputChart
                  :output="activation.output"
                  :score="activation.result.score"
                />
              </div>

              <FiringRulesTable :rules="activation.rules" :limit="10" />
            </template>
          </div>
        </div>
      </section>

      <!-- Control surface -->
      <section id="surface" class="section" aria-labelledby="surface-title">
        <div class="section-head">
          <h2 id="surface-title">
            <span class="section-num mono">04</span>
            Control surface
          </h2>
          <p class="section-note">
            Risk score across two inputs while the third is held fixed. Each
            slice is precomputed through the model; switch to the 3D surface for
            the full landscape.
          </p>
        </div>
        <div class="panel">
          <div v-if="surfaceError" class="notice notice-warn">
            {{ surfaceError }}
          </div>
          <SurfaceView v-else-if="surfaces" :surfaces="surfaces.surfaces" />
          <div v-else class="inline-loading">
            <span class="spinner" aria-hidden="true" />
            Loading control surface…
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.pipeline {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 0;
  margin: 0;
  padding: 0;
  list-style: none;
  color: var(--ink-2);
  font-family: var(--font-mono);
  font-size: 11px;
}

.pipeline li {
  display: inline-flex;
  align-items: center;
}

.pipeline li + li::before {
  margin: 0 8px;
  color: var(--rule-strong);
  content: '/';
}

.section-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 0;
  margin-top: 12px;
}

.section-nav a {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  padding: 2px 14px;
  border-left: 1px solid var(--rule);
  color: var(--muted);
  font-size: 13px;
  transition: color 0.12s ease;
}

.section-nav a:first-child {
  padding-left: 0;
  border-left: 0;
}

.section-nav a:hover {
  color: var(--ink);
}

.section-nav .mono {
  color: var(--muted);
  font-size: 10.5px;
}

.membership-panel {
  padding-top: 8px;
}

.membership-body {
  padding-top: 16px;
}

.membership-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(300px, 1fr);
  gap: 24px;
  align-items: start;
}

.membership-side {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.membership-desc {
  color: var(--ink-2);
  font-size: 13.5px;
  line-height: 1.5;
}

.term-swatch {
  display: inline-block;
  width: 9px;
  height: 9px;
  margin-right: 7px;
  border-radius: 2px;
}

.breakpoint-table td {
  white-space: nowrap;
}

.activation-panel {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.activation-inputs {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px 24px;
}

.activation-output {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding-top: 18px;
  border-top: 1px solid var(--rule);
}

@media (max-width: 1040px) {
  .membership-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 860px) {
  .activation-inputs {
    grid-template-columns: 1fr;
    gap: 16px;
  }
}

@media (max-width: 560px) {
  .section-nav a {
    padding: 2px 10px;
  }
}
</style>
