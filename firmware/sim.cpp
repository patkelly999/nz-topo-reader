// Runs the screens on this computer: sim <sd folder> <topo|day> <keys> <out folder>
// keys: l r u d o b, capitals = held, . = save a picture
#include <sys/stat.h>
#include <dirent.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "../core/KMaps.h"
using namespace kmaps;
static size_t readBytes=0;static int opens=0;
struct F:File{FILE*f;uint32_t n;F(FILE*f):f(f){fseek(f,0,SEEK_END);n=ftell(f);}~F()override{fclose(f);}uint32_t size()override{return n;}
 bool read(uint32_t o,void*p,uint32_t l)override{readBytes+=l;return !fseek(f,o,SEEK_SET)&&fread(p,1,l,f)==l;}};
struct Hst:Host{std::string sd;std::string p(const char*x){return sd+x;}
 std::unique_ptr<File>open(const char*x)override{FILE*f=fopen(p(x).c_str(),"rb");if(!f)return nullptr;++opens;return std::unique_ptr<File>(new F(f));}
 bool exists(const char*x)override{struct stat s;return !stat(p(x).c_str(),&s);}
 bool write(const char*x,const void*d,uint32_t n)override{FILE*f=fopen(p(x).c_str(),"wb");if(!f)return false;bool ok=fwrite(d,1,n,f)==n;fclose(f);return ok;}
 void listRootFolders(std::vector<std::string>&o)override{DIR*d=opendir(sd.c_str());while(auto*e=readdir(d))if(e->d_type==DT_DIR||e->d_type==DT_LNK)o.push_back(e->d_name);closedir(d);}
 void*alloc(size_t n)override{return malloc(n);}};
int main(int,char**v){Hst h;h.sd=v[1];App a(h,strcmp(v[2],"day")?Mode::Topo:Mode::Buildings);
 if(!a.begin()){printf("begin: %s\n",a.message());return 1;}
 Canvas k;k.hi=(uint8_t*)malloc(PLANE);k.lo=(uint8_t*)malloc(PLANE);a.draw(k);int n=0;
 for(const char*s=v[3];*s;++s){if(*s=='.'){char o[300];snprintf(o,300,"%s/%02d.pgm",v[4],n++);FILE*f=fopen(o,"wb");fprintf(f,"P5\n480 800\n255\n");static const uint8_t T[4]={238,80,165,22};
   for(int y=0;y<H;++y)for(int x=0;x<W;++x){int i=(W-1-x)*COL+(y>>3),b=7-(y&7);fputc(T[((k.hi[i]>>b&1)<<1)|(k.lo[i]>>b&1)],f);}fclose(f);printf("%s grey=%d read=%zuK opens=%d\n",o,k.grey,readBytes/1024,opens);continue;}
  const char*q=strchr("boblrud",*s|32);Key kk;switch(*s|32){case'b':kk=Key::Back;break;case'o':kk=Key::Ok;break;case'l':kk=Key::Left;break;case'r':kk=Key::Right;break;case'u':kk=Key::Up;break;default:kk=Key::Down;}(void)q;
  readBytes=0;opens=0;Act r=a.key(kk,!(*s&32));if(r==Act::Redraw)a.draw(k);else if(r==Act::Exit){printf("exit\n");a.save();}else if(r==Act::OpenFile)printf("open %s\n",a.filePath().c_str());}
 a.save();}
