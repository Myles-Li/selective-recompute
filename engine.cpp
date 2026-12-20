// Single-request C++17 implementation. Only the evaluator calls the interpreter.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr int D=4, N=96, Q=1<<20;
using Vec=array<double,D>;
using State=array<int,N>;
using Clock=chrono::steady_clock;
const string alphabet="abcd>=?@._";
struct Sample { int n,k,id; vector<string> lines; };
struct Params {
    double pool[10][2], gate[10][3], beta,c;
    explicit Params(string path){
        ifstream f(path);
        for(auto &v:pool) for(double &x:v){f>>x;x=exp(x);}
        for(auto &v:gate) for(double &x:v) f>>x;
        if(!(f>>beta>>c)) throw runtime_error(path);
    }
};
struct Token { Vec key{},query{}; int op,value; };
Token encode(const Params& p,const string& s){
    Token u;
    double g[3]={},den[2]={};
    int prev=-1;
    for(char c:s){
        int a=int(alphabet.find(c));
        if(a<0)throw runtime_error("alphabet");
        for(int j=0;j<3;++j)g[j]+=p.gate[a][j];
        if(prev>=0) for(int j=0;j<2;++j) {
            double v=p.pool[prev][j]; den[j]+=v;
            if(a<D)(j?u.query:u.key)[a]+=v;
        }
        prev=a;
    }
    for(int j=0;j<D;++j){u.key[j]/=den[0];u.query[j]/=den[1];}
    u.op=int(max_element(g,g+3)-g);
    u.value=int(max_element(u.query.begin(),u.query.end())-u.query.begin());
    return u;
}
struct Book {
    int w[N],p,total;
    bool dom;
    void build(int n,const double *s){
        p=int(max_element(s,s+n)-s);
        total=0;
        for(int j=0;j<n;++j){
            w[j]=max(1,int(Q*exp(s[j]-s[p])+.5));
            total+=w[j];
        }
        dom=2*w[p]>total;
    }
    // A tight test for one head with known labels on at most two positions.
    bool pins(int a,int b,const State& h,int target) const {
        int known[D]={};
        known[h[a]]+=w[a];
        int slack=total-w[a];
        if(b>=0&&b!=a){known[h[b]]+=w[b];slack-=w[b];}
        for(int d=0;d<D;d++)if(d!=target&&
            known[target]<known[d]+slack+(d<target))return false;
        return true;
    }
    int spare(int n,int a) const {
        int alt=-1;
        for(int j=0;j<n;j++)if(j!=a&&(alt<0||w[j]>w[alt]))alt=j;
        return alt;
    }
    int read(int n,const State &h) const {
        if(dom)return h[p];
        int count[D]={};
        for(int j=0;j<n;++j)count[h[j]]+=w[j];
        return int(max_element(count,count+D)-count);
    }
};
struct Row {
    int op,value;
    Book head;
};
struct Net {
    Row rows[N];
    // For a given name, second-query scores are shared across rows.
    double score[D][N];
    Book branches[D][N];
    bool ready[D][N]={};
    int n;
    Net(const Params& p,const vector<string> &lines):n(int(lines.size())){
        Vec keys[N];
        for(int i=0;i<n;i++){
            Token u=encode(p,lines[i]);
            keys[i]=u.key;
            Row &r=rows[i];
            r.op=i?u.op:0; r.value=u.value;
            for(int d=0;d<D;d++)score[d][i]=p.beta*keys[i][d]+p.c*(double(i)/n);
            if(!r.op)continue;
            double s[N];
            for(int j=0;j<i;j++)
                s[j]=p.beta*inner_product(keys[j].begin(),keys[j].end(),u.query.begin(),0.)+p.c*(double(j)/n);
            r.head.build(i,s);
        }
    }
    const Book& get(int i,int d) {
        if(!ready[d][i]){
            branches[d][i].build(i,score[d]);
            ready[d][i]=true;
        }
        return branches[d][i];
    }
    bool refine(int i,const State &h,int a,int &b,int y){
        Row &r=rows[i];
        int d=r.head.read(i,h);
        if(b<0||b==a){
            const Book &e=(!r.head.dom||r.op==1)?r.head:get(i,d);
            b=e.spare(i,a);
        }
        return r.head.pins(a,b,h,d)&&(r.op==1||get(i,d).pins(a,b,h,y));
    }
    int row(int i,const State &h,int &a,int &b,bool &ok) {
        const Row& r=rows[i];
        a=b=-1;ok=true;
        if(!r.op)return r.value;
        a=r.head.p;ok=r.head.dom;
        int v=r.head.read(i,h);
        if(r.op==1)return v;
        const Book &alt=get(i,v);
        b=alt.p;ok=ok&&alt.dom;
        return alt.read(i,h);
    }
};
State solve(const vector<string>& lines) {
    State h{}; int mem[D]={};
    int i=0;
    for(const auto &s:lines){
        int d=-1,x=-1;
        for(size_t j=0;j+1<s.size();j+=2){
            int a=s[j+1]-'a';
            switch(s[j]){
            case '>':d=a;break;
            case '=':x=a;break;
            case '?':x=mem[a];break;
            case '@':x=mem[mem[a]];break;
            }
        }
        if(d<0||x<0)throw runtime_error("syntax");
        h[i++]=mem[d]=x;
    }
    return h;
}
enum Pol {FULL,PASS,ORD,SPAN,BROAD,ALL,CERT,PAIR,TOP,FIRST,SECOND,COLD,MASS,NEAR,STOP,NEST,FIXED,SYM};
const vector<string> names={"dense","sweep","ordered","suffix","prefix","union","cert","pair","top","first","second","cold","mass","near","stop","nested","fixed","symbolic"};
struct Cost {
    int updates=0, probes=0, notes=0, wake=0, replacements=0, forced=0;
    int moves=0, joints=0, switches=0, read=0, many=0, switchedWake=0;
    uint64_t hash=0;
};
struct Watch {
    int a=-1,b=-1;
    bool ok=true;
};
inline int limit(int T,int w){return (T*w+3)/4;}
template<bool log>
State run(Net& m,int T,int pol,int warm,Cost &c,State *path=nullptr){
    int n=m.n;
    State x{},tmp{};
    State *h=&x,*dst=&tmp;
    Watch w[N];
    int sub[N][D+1],num[N]={};
    bool on[N],changed[N]={},old[N]={};
    fill(on,on+n,true);
    if(pol==ORD){
        if(T<n)throw runtime_error("insufficient horizon");
        for(int i=0;i<n;i++){
            int a,b;bool ok;
            x[i]=m.row(i,x,a,b,ok);
        }
        c.updates=n;
        return x;
    }
    if(pol==FIXED)T=limit(T,warm);
    if(pol==SPAN){
        int start=0;
        for(int t=0;t<T&&start<n;t++){
            int first=n;
            for(int i=start;i<n;i++){
                int a,b;bool good;
                (*dst)[i]=m.row(i,*h,a,b,good);
                if constexpr(log){++c.updates;c.read+=(a>=0)+(b>=0);}
                if((*dst)[i]!=(*h)[i])first=min(first,i);
            }
            if(first>=n)break;
            // All earlier positions had equal values in both buffers.
            (*h)[first]=(*dst)[first];
            start=first+1;
            swap(h,dst);
        }
        return *h;
    }
    if(pol==ALL||pol==MASS){
        for(int i=1;i<n;i++){
            const Row &r=m.rows[i];
            if(!r.op)continue;
            int count=r.op==1?1:D+1;
            double mass[N]={};
            for(int j=0;j<count;j++){
                const Book& e=j==0?r.head:m.get(i,j-1);
                sub[i][num[i]++]=e.p;
                w[i].ok&=e.dom;
                if(pol==MASS)for(int l=0;l<i;l++) mass[l]+=double(e.w[l])/e.total;
            }
            if(pol==MASS) {
                w[i].a=int(max_element(mass,mass+i)-mass);
                mass[w[i].a]=-1.;
                w[i].b=i>1?int(max_element(mass,mass+i)-mass):-1;
            }else{
                sort(sub[i],sub[i]+num[i]);
                num[i]=int(unique(sub[i],sub[i]+num[i])-sub[i]);
            }
        }
    }
    for(int t=0;t<T;t++){
        int earliest=n, moves=0,active=0;
        for(int i=0;i<n;i++){
            changed[i]=false;
            (*dst)[i]=(*h)[i];
            if(!on[i])continue;
            ++active;
            int a,b; bool ok;
            int val=m.row(i,*h,a,b,ok);
            (*dst)[i]=val;
            if(pol==PAIR&&!ok)ok=m.refine(i,*h,a,b,val);
            if constexpr(log){
                ++c.updates;
                c.read+=(a>=0)+(b>=0);
                if(!ok)++c.many;
                if(t&&b>=0&&w[i].b!=b&&(pol==CERT||pol==PAIR||pol==TOP)){
                    ++c.switches;
                    if(!old[i])++c.switchedWake;
                }
            }
            if(pol==CERT||pol==PAIR||pol==TOP||pol==FIRST||pol==SECOND||(pol==COLD&&t==0)){
                if(pol==FIRST)b=-1;
                if(pol==SECOND&&b>=0)a=-1;
                if constexpr(log)c.replacements+=t&&w[i].b!=b;
                w[i]={a,b,ok};
            }
            if((*h)[i]!=val){
                changed[i]=true;++moves;earliest=min(earliest,i);
            }
        }
        swap(h,dst);
        if constexpr(log){
            if(path)path[t]=*h;
            c.moves+=moves;c.joints+=moves>=2;
            for(int i=0;i<n;i++)c.hash=5*c.hash+(*h)[i]+1;
        }
        if(t+1==T)break;
        if(pol!=FULL&&pol!=FIXED&&moves==0){
            if constexpr(log)for(int q=t+1;q<T;q++){
                if(path)path[q]=*h;
                for(int i=0;i<n;i++)c.hash=5*c.hash+(*h)[i]+1;
            }
            break;
        }
        if(pol==FULL||pol==PASS||pol==FIXED||t+1<warm){
            if constexpr(log)copy(on,on+n,old);
            continue;
        }
        if(pol==NEST){
            int keep=(active*3)/4;
            for(int j=1;j>=0;--j)for(int i=0;i<n;i++)
                if(on[i]&&int(changed[i])==j){
                    on[i]=keep>0;
                    if(keep>0)--keep;
                }
            continue;
        }
        for(int i=0;i<n;i++){
            bool next=false;
            if(pol==STOP)next=on[i]&&changed[i];
            else if(pol==BROAD||(pol==ALL&&!w[i].ok)){
                next=i>earliest;
                if constexpr(log)c.probes++;
            }else if(pol==ALL){
                for(int j=0;j<num[i];j++) next|=changed[sub[i][j]];
                if constexpr(log)c.probes+=num[i];
            }else if((pol==CERT||pol==PAIR)&&!w[i].ok){
                next=true;
                if constexpr(log)c.forced++;
            }else{
                int a=pol==NEAR?i-1:w[i].a;
                int b=pol==NEAR?i-2:w[i].b;
                next=(a>=0&&changed[a])|(b>=0&&b!=a&&changed[b]);
                if constexpr(log)c.probes+=(a>=0)+(b>=0&&b!=a);
            }
            if constexpr(log){
                c.notes+=next&&pol!=STOP&&!((pol==CERT||pol==PAIR)&&!w[i].ok);
                c.wake+=next&&!on[i];
                old[i]=on[i];
            }
            on[i]=next;
        }
    }
    return *h;
}
string repr(const State &x,int n){
    string s;
    for(int i=0;i<n;i++)s+=char('a'+x[i]);
    return s;
}
vector<pair<int,int>> plans(int T,int n,bool tune){
    vector<pair<int,int>> r;
    for(int p=FULL;p<=SYM;p++){
        if(p==ORD&&T<n)continue;
        for(int w=1;w<=((p>=BROAD&&p<=FIXED&&tune)?4:1);w++)r.emplace_back(p,w);
    }
    return r;
}
int config[N+1][N+1][SYM+1]={};
void load_grid(const string& file){
    ifstream f(file);
    int n,t,w,lost,cost,total,count=0; string pol;
    while(f>>n>>t>>pol>>w>>lost>>cost>>total){
        auto it=find(names.begin(),names.end(),pol);
        if(it==names.end()||n<1||n>N||t<1||t>N||w<1||w>4) throw runtime_error("grid");
        config[n][t][it-names.begin()]=w;
        count++;
    }
    if(count!=105)throw runtime_error("incomplete grid");
}
void accuracy(const Params& p,const Sample& u,int T,bool tune){
    int n=u.n;
    Net net(p,u.lines);
    auto label=solve(u.lines);
    Cost ref;
    State path[N],other[N];
    State live=run<true>(net,T,FULL,1,ref,path);
    for(auto [pol,w]:plans(T,n,true)){
        if(!tune&&w!=1&&w!=config[n][T][pol])continue;
        Cost c;
        bool safe=pol==CERT||pol==PAIR||pol==BROAD||pol==ALL;
        State h=pol==SYM?label:run<true>(net,T,pol,w,c,safe?other:nullptr);
        if(safe&&!equal(path,path+T,other))throw runtime_error("unequal states");
        if(!tune&&pol!=SYM){
            Net fresh(p,u.lines);
            Cost cc;
            if(run<false>(fresh,T,pol,w,cc)!=h)throw runtime_error("untimed discrepancy");
        }
        int errors=0;
        for(int j=0;j<n;++j)errors+=live[j]!=h[j];
        if((pol==BROAD||pol==ALL||pol==PAIR||pol==CERT)&&c.hash!=ref.hash)throw runtime_error("trajectory");
        if((pol==PASS||pol==SPAN||pol==ORD)&&errors)throw runtime_error("strong");
        cout<<n<<','<<u.k<<','<<u.id<<','<<T<<','<<names[pol]<<','<<w<<','
            <<(live==label)<<','<<(h==label)<<','<<errors<<','<<c.updates<<','<<c.read<<','
            <<c.probes<<','<<c.notes<<','<<c.wake<<','<<c.forced<<','<<c.moves<<','<<c.joints
            <<','<<c.switches<<','<<c.switchedWake<<','<<c.many<<','<<c.hash<<','
            <<((errors||pol==FULL)?repr(h,n):"-")<<'\n';
    }
}
// Hash the returned buffer in the timed caller to make the work observable.
uint64_t consume(const State &h,int n) {
    uint64_t v=17;
    for(int i=0;i<n;i++)v=31*v+h[i];
    return v;
}
uint64_t single(const Params& p,const Sample& u,int T,int pol,int w){
    if(pol==SYM)return consume(solve(u.lines),u.n);
    Net net(p,u.lines);
    Cost c;
    auto h=run<false>(net,T,pol,w,c);
    return consume(h,u.n);
}
// Diagnostic only: hot phase with every branch pre-compiled.
uint64_t repeated(const Params &p,const Sample &u,int T,int pol,int w,int loops,long long &elapsed){
    Net net(p,u.lines);
    for(int i=1;i<u.n;i++)if(net.rows[i].op==2)
        for(int d=0;d<D;d++)net.get(i,d);
    Cost c;
    uint64_t sum=0;
    auto begin=Clock::now();
    for(int j=0;j<loops;j++)sum+=consume(run<false>(net,T,pol,w,c),u.n);
    elapsed+=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-begin).count();
    return sum;
}
void timing(const Params &p,const vector<Sample>& items,int n,int T,int reps,int loops){
    mt19937 g(11737+n+T);
    vector<const Sample*> batch;
    for(const auto &u:items)if(u.n==n&&u.id<32)batch.push_back(&u);
    auto options=plans(T,n,false);
    uint64_t check=0;
    for(int r=-1;r<reps;r++){
        shuffle(options.begin(),options.end(),g);
        for(auto [pol,w]:options){
            if(config[n][T][pol])w=config[n][T][pol];
            uint64_t checksum=0;
            auto begin=Clock::now();
            for(int l=0;l<loops;l++)for(auto s:batch)
                checksum+=single(p,*s,T,pol,w);
            auto dt=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-begin).count();
            long long hot=0;
            if(pol!=SYM){
                uint64_t h=0;
                for(auto s:batch) h+=repeated(p,*s,T,pol,w,loops,hot);
                if(h!=checksum)throw runtime_error("hot discrepancy");
            }
            if(pol==FULL||pol==BROAD||pol==PASS||pol==ALL||pol==PAIR||pol==CERT||pol==SPAN||pol==ORD){
                if(!check)check=checksum;
                if(check!=checksum)throw runtime_error("timing disagreement");
            }
            cout<<n<<','<<T<<','<<r<<','<<names[pol]<<','<<w<<','<<batch.size()*loops
                <<','<<dt<<','<<hot<<','<<checksum<<','<<sizeof(Net)<<'\n';
        }
    }
}
#ifndef EVENTS
int main(int argc,char **argv){
    ios::sync_with_stdio(false);
    if(argc<4)return 2;
    Params p(argv[1]);
    ifstream f(argv[2]);
    vector<Sample> items;
    Sample u;
    while(f>>u.n>>u.k>>u.id) {
        if(u.n<5||u.n>N)throw runtime_error("length");
        u.lines.resize(u.n);
        for(auto &s:u.lines)if(!(f>>s))throw runtime_error("data");
        items.push_back(u);
    }
    if(items.empty())return 3;
    string mode=argv[3];
    if(mode=="test"||mode=="bench")load_grid(argc>4?argv[4]:"");
    if(mode=="bench"){
        if(argc<7)return 4;
        cout<<"n,T,rep,policy,w,requests,ns,hot,checksum,net_bytes\n";
        for(int n:{24,48,96})for(int t:{5,n})
            timing(p,items,n,t,stoi(argv[5]),stoi(argv[6]));
    }else{
        cout<<"n,k,id,T,policy,w,base,correct,diff,updates,reads,probes,notes,wake,forced,moves,joint,switches,switchwake,weak,hash,pred\n";
        for(auto &z:items)for(int t:{5,z.n})accuracy(p,z,t,mode=="grid");
    }
}

#endif
