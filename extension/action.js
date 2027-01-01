// Chrome grants temporary access only when the user invokes this action.
chrome.action.onClicked.addListener(async ({id: tabId}) => {
  try {
    await chrome.scripting.executeScript({
      target: {tabId}, files: ['probe.js']
    });
  } catch {
    await chrome.action.setBadgeText({tabId, text: 'N/A'}).catch(() => {});
  }
});
