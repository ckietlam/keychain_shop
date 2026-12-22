const newman = require('newman');
const environment = require('./local.postman_environment.json');
for (const [key, name] of [['adminKey','ADMIN_API_KEY'], ['internalSecret','INTERNAL_API_SECRET']]) {
  const value = process.env[name];
  if (!value) throw Error('Missing '+name);
  environment.values.find(item => item.key === key).value = value;
}
newman.run({collection:require('./craft3d.postman_collection.json'), environment, reporters:[], timeoutRequest:5000}, (error, result) => {
  if (error) { console.error(error.message); process.exitCode=1; return; }
  console.log(result.run.stats.assertions);
  for (const failure of result.run.failures) console.log(failure.source.name, failure.error.message);
  process.exitCode=Number(Boolean(result.run.failures.length));
});
