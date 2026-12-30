import {test,expect} from '@playwright/test';
const password=process.env.DEMO_PASSWORD;
for(const role of ['owner','frontdesk','trainer','member']){
 test(`${role}: login, reload, logout`,async({page})=>{
  await page.goto('/');
  await page.getByLabel('Username').fill(`demo_${role}`);
  await page.getByLabel('Password',{exact:true}).fill(password);
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await expect(page.getByRole('heading',{name:['owner','frontdesk'].includes(role)?'Dashboard':'Workspace',exact:true})).toBeVisible();
  await page.reload();
  await expect(page.getByRole('button',{name:'Sign out'})).toBeVisible();
  if(role==='member'){
   await expect(page.getByRole('button',{name:'Expenses',exact:true})).toHaveCount(0);
   const response=await page.request.get('/api/expenses/');
   expect(response.status()).toBe(403);
  }
  await page.getByRole('button',{name:'Sign out'}).click();
  await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
 });
}
test('anonymous member records denied',async({request})=>{
 expect((await request.get('/api/members/')).status()).toBe(403);
});
