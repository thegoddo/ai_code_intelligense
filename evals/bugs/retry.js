// Call the function again if it fails, up to 3 attempts in total.
async function retry(action) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      return action(); // BUG
    } catch (error) {
      if (attempt === 3) throw error;
    }
  }
}
