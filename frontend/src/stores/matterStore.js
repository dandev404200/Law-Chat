import { ref, watch } from 'vue';

const STORAGE_KEY = 'selected_matter';

// Mock matters data
const matters = [
  { id: 1, name: 'Smith v. Jones', client: 'Tech Corp Inc.' },
  { id: 2, name: 'Estate of H. Ford', client: 'Ford Family Trust' },
  { id: 3, name: 'Merger Acquisition', client: 'OmniConsumer Products' },
  { id: 'admin', name: 'General / Admin', client: 'Internal Firm Work' }
];

// Load selected matter from localStorage or default to first matter
const loadSelectedMatter = () => {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {
    try {
      const parsed = JSON.parse(saved);
      // Verify the matter still exists in our list
      const exists = matters.find(m => m.id === parsed.id);
      return exists || matters[0];
    } catch (e) {
      console.error('Error loading selected matter:', e);
      return matters[0];
    }
  }
  return matters[0];
};

// Reactive state
const selectedMatter = ref(loadSelectedMatter());

// Watch for changes and save to localStorage
watch(selectedMatter, (newMatter) => {
  if (newMatter) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(newMatter));
  }
}, { deep: true });

// Actions
const selectMatter = (matter) => {
  selectedMatter.value = matter;
};

// Export store
export const useMatterStore = () => {
  return {
    matters,
    selectedMatter,
    selectMatter
  };
};
