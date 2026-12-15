/* Optional Linux check using the platform C runtime. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(void){
 char key[64],window[73];
 int n,y,m,d;
 long long mid;
 unsigned long long ticks=0;
 while(scanf("%63s%d",key,&n)==2){
  if(setenv("TZ",key,1)||n<1)return 1;
  tzset();
  for(int i=0;i<n;i++){
   if(scanf("%d%d%d%lld %72[01]",&y,&m,&d,&mid,window)!=5)return 2;
   for(int j=0;j<288;j++){
    time_t t=mid-86400+j*900;
    struct tm x;
    if(!localtime_r(&t,&x))return 3;
    int hit=(x.tm_year+1900==y&&x.tm_mon+1==m&&x.tm_mday==d);
    if(hit!=window[j/4]-'0'){fprintf(stderr,"Mismatch %s %d-%d-%d %d\n",key,y,m,d,j);return 4;}
    ticks++;
   }
  }
 }
 printf("%llu\n",ticks);
 return ticks!=42272064;
}
