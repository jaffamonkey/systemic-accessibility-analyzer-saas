
function buildTopNav() {
  const path = window.location.pathname;
  const currentMap = [
    ['projectGuideLink', /tools_guide\.html$/],
    ['componentGuideLink', /component_learning_guide\.html$/],
    ['dashboardGuideLink', /dashboard_guide\.html$/],
    ['workbookGuideLink', /workbook_guide\.html$/],
    ['roadmapGuideLink', /roadmap_guide\.html$/],
    ['dataPrivacyLink', /data_privacy\.html$/]
  ];

  currentMap.forEach(([id, regex]) => {
    const el = document.getElementById(id);
    if (el && regex.test(path)) {
      el.classList.add('is-current');
      el.setAttribute('aria-current', 'page');
    }
  });
}
buildTopNav();
