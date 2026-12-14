(() => {
  const script = document.currentScript;
  if (!script || typeof window.Eye?.init !== 'function') return;
  if (!['devopshandbook.ir', 'www.devopshandbook.ir'].includes(location.hostname)) return;
  const { endpoint, tenant, ingestKey } = script.dataset;
  window.Eye.init({
    endpoint,
    tenant,
    apiKey: ingestKey,
    batchSize: 1,
    storageKey: `eye_session_devopshandbook_${tenant}`,
    autoTrack: {
      pageView: true,
      clicks: false,
      pageExit: false,
      formSubmit: false,
      scrollDepth: false,
      rageClicks: false,
      outboundLinks: false,
      jsErrors: false,
      copyText: false,
      video: false,
      fileDownloads: false,
      fieldChanges: false,
      tabFocus: false,
      print: false,
      deadClicks: false,
      search: false,
      elementVisibility: false,
      idle: false,
      connectivity: false,
    },
  });
})();
