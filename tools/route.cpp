// A* routing on a 0.1 mm grid. Rev A uses two signal layers and negotiated
// congestion. SIMM72 reserves escapes first and routes on four signal layers.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <vector>
using namespace std;
#ifdef SIMM72
constexpr int W=1281,H=1041;
constexpr bool wide=true;
#else
constexpr int W=1001,H=751;
constexpr bool wide=false;
#endif
constexpr int N=W*H, INF=100000000;
constexpr int layers=wide?4:2;
constexpr double radius[]={.65,1.0,1.9,wide?2.0:2.25};
struct Pad {int p; string ref,number; bool th;};
struct Route {int width; vector<int> path; bool plane;};
struct Net {string name; vector<Pad> pads; vector<Route> routes; int id;};
struct Cell {
    int hard[4]={}, used[4]={}, history=0;
    int dist=INF, prev=-1;
    bool target=false, closed=false;
};
static vector<Cell> cells(layers*N);
static int plane[N], via[N];
static vector<int> stencils[4][4];
static map<string,Net> nets;
static vector<int> touched;
int X(int p){return p%W;}
int Y(int p){return p%N/W;}
int flip(int p){return p<N?p+N:p-N;}
int length(int a,int b){
    int x=abs(X(a)-X(b)),y=abs(Y(a)-Y(b));
    return 10*max(x,y)+4*min(x,y);
}
Net & getnet(const string &s){
    auto &n=nets[s];
    if(!n.id){n.name=s;n.id=nets.size();}
    return n;
}
void obstacle(int id,int layer,double x,double y,double w,double h,bool roundpad){
    for(int j=max(0,int(y-h-6));j<=min(H-1,int(y+h+6));j++)
    for(int i=max(0,int(x-w-6));i<=min(W-1,int(x+w+6));i++){
        double dx=abs(i-x),dy=abs(j-y);
        double d=roundpad?hypot(dx,dy)-w:hypot(max(0.,dx-w),max(0.,dy-h));
        int p=i+W*j;
        for(int z=0;z<layers;z++)if(layer==2 || z==layer){
            Cell &c=cells[p+z*N];
            for(int k=0;k<3;k++) if(d<radius[k]+1.34){
                int &v=c.hard[k];
                v=(!v || v==id)?id:-1;
            }
        }
        // No via-in-pad, including same-net pads.
        if(d<radius[3]+1.31)cells[p].hard[3]=-1;
    }
}
void stamp(int p,int width,int delta){
    int start=width==3?0:p/N, end=width==3?layers-1:p/N;
    for(int k=0;k<4;k++)for(int offset:stencils[width][k]){
        int q=p%N+offset;
        if(k==3)cells[q].used[k]+=delta;
        else for(int z=start;z<=end;z++)cells[q+z*N].used[k]+=delta;
    }
}
template<class F> void each(Net &n,F f){
    for(auto &r:n.routes){
        int last=-1;
        for(int p:r.path){
            f(p,r.width);
            if(last>=0 && p/N!=last/N)f(p%N,3);
            last=p;
        }
        if(r.plane)f(last%N,3);
    }
}
struct Step {
    int score,p,cost;
    bool operator<(const Step &s)const{return score>s.score;}
};
int penalty=10;
bool polish=false, escape=false;
set<int> failed;
bool solve(Net &n,Pad from,int width,vector<int> &tree,bool supply){
    priority_queue<Step> heap;
    int x0=W,y0=H,x1=0,y1=0;
    for(int t:tree){
        cells[t].target=true;
        x0=min(x0,X(t));y0=min(y0,Y(t));x1=max(x1,X(t));y1=max(y1,Y(t));
    }
    auto visit=[&](int p,int g,int prev){
        Cell &c=cells[p];
        if(c.dist<=g || c.closed)return;
        if(c.dist==INF)touched.push_back(p);
        c.prev=prev;c.dist=g;
        int h=0;
        if(!supply){
            int dx=max({0,x0-X(p),X(p)-x1}),dy=max({0,y0-Y(p),Y(p)-y1});
            h=10*max(dx,dy)+4*min(dx,dy);
        }
        if(wide)h+=h/4;
        heap.push({g+h,p,g});
    };
    visit(from.p,0,-1);
    if(from.th)for(int z=1;z<layers;z++)visit(from.p+N*z,0,-1);
    int best=INF,dest=-1; bool usevia=false;
    while(!heap.empty()){
        auto [score,p,g]=heap.top();heap.pop();
        Cell &c=cells[p];
        if(score>=best)break;
        if(g!=c.dist)continue;
        if(wide)c.closed=true;
        if(escape && g>1100)break;
        if(wide && polish && touched.size()>1400000)break;
        if(c.target){dest=p;usevia=false;break;}
        int q=p%N;
        Cell &v=cells[q];
        if(!v.hard[3] && !via[q] && !(polish && v.used[3])){
            int vc=(v.used[3]?penalty*4:0)+v.history+cells[q+N].history;
            if(supply){
                if((escape || n.name=="GND" || plane[q]==n.id) && g+vc+50<best){
                    best=g+vc+50;dest=p;usevia=true;
                }
            }else if(wide){
                for(int z=0;z<layers;z++)if(z!=p/N)
                    visit(q+N*z,g+(n.name=="CLK25"?5000:125),p);
            }else if(!cells[flip(p)].hard[width] || cells[flip(p)].hard[width]==n.id){
                visit(flip(p),g+vc+(n.name=="CLK25"?5000:195)+(cells[flip(p)].used[width]?penalty:0),p);
            }
        }
        for(int d:{1,-1,W,-W,W+1,W-1,1-W,-1-W}){
            int u=p+d;
            if(X(u)<8 || X(u)>W-9 || Y(u)<8 || Y(u)>H-9)continue;
            Cell &b=cells[u];
            if(b.hard[width] && b.hard[width]!=n.id)continue;
            if(polish && b.used[width])continue;
            int cost=(abs(d)==1 || abs(d)==W)?10:14;
            if(c.prev>=0 && p-c.prev!=d)cost+=13;
            if(supply || n.name=="CLK25" || n.name=="SW_5V")cost*=4;
            visit(u,g+cost+(b.used[width]?penalty:0)+b.history,p);
        }
    }
    for(int t:tree)cells[t].target=false;
    if(dest>=0){
        Route r{width,{},usevia};
        for(int p=dest;p!=-1;p=cells[p].prev)r.path.push_back(p);
        reverse(r.path.begin(),r.path.end());
        // A bend immediately after a via is allowed; keep distinct holes apart.
        for(size_t i=0;i<r.path.size();i++){
            int u=r.path[i];
            if((i && u/N!=r.path[i-1]/N) || (i+1==r.path.size() && usevia)){
                for(int off:stencils[3][3]) via[u%N+off]++;
                for(int z=0;z<layers;z++)if(z!=u/N)tree.push_back(u%N+z*N);
            }
            tree.push_back(u);
        }
        n.routes.push_back(move(r));
    }
    for(int p:touched){cells[p].dist=INF;cells[p].closed=false;}
    touched.clear();
    return dest>=0;
}
bool route(Net &n){
    auto pads=n.pads;
    string s=n.name;
    bool supply=s=="GND" || s=="V3V3" || s=="MOD_5V" || s=="PI_5V" || s=="V1V1";
    vector<int> tree;
    n.routes.clear();
    if(!supply){
        tree.push_back(pads.back().p);
        if(pads.back().th)for(int z=1;z<layers;z++)tree.push_back(pads.back().p+z*N);
        pads.pop_back();
    }
    while(!pads.empty()){
        int which=0,best=INF;
        if(!supply)for(int i=0;i<int(pads.size());i++)for(int t:tree){
            int d=length(pads[i].p,t);
            if(d<best){best=d;which=i;}
        }
        Pad pad=pads[which];pads.erase(pads.begin()+which);
        if(supply && pad.th)continue;
        int w=0;
        if(supply && pad.ref!="U7")w=1;
        if(s=="V2V5")w=1;
        if(s=="SW0"||s=="SW1"||s=="SW2"||s=="AUX_RAW"||s=="SW_5V"||
           (supply && (pad.ref=="R48"||pad.ref[0]=='L'||pad.ref=="U12"||s=="PI_5V")))w=2;
        if(pad.ref=="U13")w=0;
        if(!solve(n,pad,w,tree,supply)){
            if(wide && polish){failed.insert(n.id);continue;}
            cerr<<"blocked "<<s<<" "<<pad.ref<<"."<<pad.number<<endl;return false;
        }
        if(pad.th)for(int z=1;z<layers;z++)tree.push_back(pad.p+z*N);
    }
    each(n,[](int p,int w){if(w==3)for(int off:stencils[3][3]) via[p+off]--;});
    return true;
}
void output(){
    ofstream f(wide?"build/paths72.txt":"build/routes.txt");
    for(auto &[name,n]:nets)for(auto &r:n.routes){
        auto &v=r.path;
        auto hole=[&](int p){f<<name<<" via "<<X(p)<<" "<<Y(p)<<"\n";};
        for(size_t i=1;i<v.size();){
            int a=v[i-1],d=v[i]-a;
            if(a/N!=v[i]/N){hole(a);i++;continue;}
            while(i+1<v.size() && v[i+1]-v[i]==d)i++;
            int b=v[i++];
            f<<name<<" track "<<a/N<<" "<<radius[r.width]*.2<<" "
             <<X(a)<<" "<<Y(a)<<" "<<X(b)<<" "<<Y(b)<<"\n";
        }
        if(r.plane)hole(v.back());
    }
}
int main(){
    for(int i=0;i<4;i++)for(int j=0;j<4;j++)
        for(int y=-6;y<=6;y++)for(int x=-6;x<=6;x++)
            if(hypot(x,y)<radius[i]+radius[j]+1.31)
                stencils[i][j].push_back(y*W+x);
    ifstream file(wide?"build/pads72.txt":"build/pads.txt");
    string ref,pin,name; int layer,roundpad; double x,y,w,h;
    while(file>>ref>>pin>>name>>layer>>x>>y>>w>>h>>roundpad){
        auto &n=getnet(name);
        obstacle(n.id,layer,x*10,y*10,w*5,h*5,roundpad);
        n.pads.push_back({int(lround(x*10)+W*lround(y*10))+(layer==1?N:0),ref,pin,layer==2});
    }
    if(!wide)for(int xx:{35,615})for(int yy:{225,715})obstacle(-1,2,xx,yy,30,30,true);
    ifstream pl(wide?"tools/planes72.txt":"tools/planes.txt");
    int l,t,r,b;
    while(pl>>name>>l>>t>>r>>b){
        for(int i=l-4;i<=r+4;i++)for(int j=t-4;j<=b+4;j++)
            if(i>=0&&j>=0&&i<W&&j<H)
                plane[i+j*W]=(i>=l+4&&i<=r-4&&j>=t+4&&j<=b-4)?getnet(name).id:0;
    }
    vector<Net*> order;
    for(auto &[s,n]:nets)if(n.pads.size()>1)order.push_back(&n);
    stable_sort(order.begin(),order.end(),[](Net *a,Net *b){return a->pads.size()>b->pads.size();});
    if(wide){
        polish=true;
        auto priority=[](const Net &n){
            auto s=n.name;
            if(s=="GND"||s=="MOD_5V"||s=="V1V1"||s=="PI_5V"||s=="V3V3"||s=="V2V5")return 0;
            if(s.rfind("SW",0)==0||s=="AUX_RAW"||s=="CLK25")return 1;
            if(s=="WP1" || s=="RDQ23" || s.rfind("WDQ",0)==0)return 2;
            if(s.find("RAS")!=string::npos || s.find("CAS")!=string::npos || s=="WE_N" || s=="F_WE_N")return 2;
            if(s.rfind("F_",0)==0 || s.rfind("CFG",0)==0 || s=="TCK"||s=="MCLK" || s=="INITN" || s=="PROGRAMN")return 3;
            if(s.find("OE_N")!=string::npos || s=="PI_SCLK")return 3;
            for(auto &pad:n.pads)if(pad.ref=="U7")return 4;
            return 5;
        };
        stable_sort(order.begin(),order.end(),[&](Net* a,Net* b){return priority(*a)<priority(*b);});
        for(auto ptr:order)if(priority(*ptr)<2){
            if(!route(*ptr) || !failed.empty())return 2;
            each(*ptr,[](int p,int w){stamp(p,w,1);});
        }
        map<int,vector<Route>> leads;
        // Reserve short SMD escapes before long traces can surround the pads.
        escape=true;
        for(auto ptr:order)if(priority(*ptr)>=2){
            auto &n=*ptr;
            for(auto &pad:n.pads){
                if(pad.th || (pad.ref[0]!='U' && pad.ref!="R125"))continue;
                vector<int> local;
                if(!solve(n,pad,0,local,true))continue;
                auto &lead=n.routes.back();
                for(int p:lead.path)stamp(p,0,1);
                pad.p=lead.path.back()%N;
                pad.th=true;
                stamp(pad.p,3,1);
            }
        }
        escape=false;
        for(auto ptr:order)if(priority(*ptr)>=2){
            auto &n=*ptr;
            leads[n.id]=n.routes;
            if(n.pads.size()==2 && n.pads.back().ref=="U7")reverse(n.pads.begin(),n.pads.end());
        }
        // Retry crowded bus groups with the constrained connections first.
        int best=INF;
        for(int pass=0;pass<12;pass++){
            failed.clear();
            for(auto ptr:order)if(priority(*ptr)>=2){
                auto &n=*ptr;
                each(n,[](int p,int w){stamp(p,w,-1);});
                if(!route(n))return 2;
                auto &lead=leads[n.id];
                n.routes.insert(n.routes.end(),lead.begin(),lead.end());
                each(n,[](int p,int w){stamp(p,w,1);});
            }
            cerr<<pass<<" deferred "<<failed.size();
            for(auto ptr:order)if(failed.count(ptr->id))cerr<<" "<<ptr->name;
            cerr<<endl;
            if(int(failed.size())<best){best=failed.size();output();}
            if(!best)break;
            for(auto ptr:order)if(priority(*ptr)>=2){
                auto &n=*ptr;
                each(n,[](int p,int w){stamp(p,w,-1);});
                n.routes=leads[n.id];
                each(n,[](int p,int w){stamp(p,w,1);});
            }
            stable_partition(order.begin(),order.end(),[](Net *n){return failed.count(n->id);});
        }
        return best==0?0:1;
    }
    for(int i=0;i<100;i++){
        int conflicts=0;
        for(auto ptr:order){
            auto &n=*ptr;
            each(n,[](int p,int w){stamp(p,w,-1);});
            bool redo=i==0;
            each(n,[&](int p,int w){
                if(cells[p].used[w]){
                    redo=true;conflicts++;
                    for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++)
                        cells[p+x+y*W].history+=max(0,24-3*(abs(x)+abs(y)));
                }
            });
            if(redo && !route(n))return 2;
            each(n,[](int p,int w){stamp(p,w,1);});
        }
        output();
        cerr<<i<<" collisions "<<conflicts<<endl;
        if(i && conflicts==0)break;
        if(i==99)return 1;
        penalty=min(350,penalty+12);
    }
    // Keep only shorter legal alternatives once the crowded channels settle.
    polish=true;
    for(auto &c:cells)c.history=0;
    auto score=[](Net &n){
        int cost=0;
        for(auto &r:n.routes){
            int d=0;
            for(size_t i=1;i<r.path.size();i++){
                int delta=r.path[i]-r.path[i-1];
                cost+=abs(delta)==N?250:(abs(delta)==1||abs(delta)==W?10:14);
                if(d && d!=delta)cost+=15;
                d=delta;
            }
        }
        return cost;
    };
    for(int pass=0;pass<3;pass++){
        for(auto ptr:order){
            auto &n=*ptr;
            if(n.name=="GND"||n.name=="V1V1"||n.name=="V3V3"||n.name=="PI_5V"||
               n.name=="MOD_5V"||n.name=="CLK25")continue;
            each(n,[](int p,int w){stamp(p,w,-1);});
            auto before=n.routes;
            int old=score(n);
            if(!route(n))return 2;
            bool clear=true;
            each(n,[&](int p,int w){if(cells[p].used[w])clear=false;});
            if(!clear || score(n)>=old)n.routes=before;
            each(n,[](int p,int w){stamp(p,w,1);});
        }
        output();
        cerr<<"polish "<<pass<<endl;
    }
    return 0;
}
