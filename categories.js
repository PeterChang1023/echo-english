// Lesson categories. Lessons without a category belong to the first one.
const CATEGORIES = [
  { id: 'toeic', name: '多益口說' },
  { id: 'interview', name: '培訓面試' },
];
const DEFAULT_CATEGORY = CATEGORIES[0].id;
const categoryOf = lesson => lesson.category || DEFAULT_CATEGORY;
