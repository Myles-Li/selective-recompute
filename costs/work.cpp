// The original methods are compiled with a template parameter for the row.
#define EVENTS
#include "generated.hpp"
#include <memory>
#include <cstring>
#include <iomanip>
#include <ctime>
using U=uint64_t;
static void require(bool test,const char* msg){if(!test)throw runtime_error(msg);}
template<int W> using V=array<float,W>;
template<int W> using Features=array<V<W>,N>;
template<int W> struct Weights {
    using Mat=array<V<W>,W>;
    vector<Mat> banks;
    V<W> embed[N][D];
    explicit Weights(bool replicas):banks(replicas?N:1){
        mt19937 g(731+W);
        for(auto &r:banks[0])for(auto& a:r) a=(int(g()%31)-15)/(float(16*max(W,1)));
        for(size_t k=1;k<banks.size();k++)banks[k]=banks[0];
        for(auto &line:embed)for(auto &v:line)for(float &a:v)a=(int(g()%511)-255)/256.f;
    }
    // Each column accumulates in input order. Vectorization is across columns.
    template<int B> inline void multiply(const V<W>* x,V<W>* out,int i) const {
        const Mat &m=banks[banks.size()==1?0:i];
        for(int a=0;a<B;a++)out[a].fill(0.f);
        for(int k=0;k<W;k++)
            for(int a=0;a<B;a++)
                for(int j=0;j<W;j++)out[a][j]+=x[a][k]*m[k][j];
        for(int a=0;a<B;a++)for(float& v:out[a])v=max(0.f,v);
    }
};
template<int W> struct Answer {
    State s{};
    Features<W> v;
    bool same(const Answer& y,int n)const{
        if(s!=y.s)return false;
        if constexpr(W>0)for(int i=0;i<n;i++)if(v[i]!=y.v[i])return false;
        return true;
    }
    U digest(int n)const{
        U h=consume(s,n);
        if constexpr(W>0){
            // All final features contribute. Use exact bits, independent of order of requests.
            U a=0;
            for(int i=0;i<n;i++){
                U b=0;
                for(float v:this->v[i]){uint32_t u;memcpy(&u,&v,4);b+=u;}
                a+=(i+1)*b;
            }
            h+=a;
        }
        return h;
    }
};
struct Bill {long long rows=0,affine=0,groups=0,vecOnly=0;};
enum Method {Suf,Cert,Poll,Late,LatePoll,Order,Reuse,Smart,Sweep,Unsafe};
const char* labels[]={"suffix","cert","poll","late","latepoll","ordered","reuse","smart","sweep","unsafe"};

template<int W,bool audit> struct Emit:Net {
    const Weights<W>& bank;
    Answer<W> &out;
    Bill &bill;
    Emit(const Params& p,const Sample& u,const Weights<W>& b,Answer<W>& dest,Bill& q):
        Net(p,u.lines),bank(b),out(dest),bill(q){}
    inline void emit(int i,int y){
        if constexpr(W>0){
            bank.template multiply<1>(&bank.embed[i][y],&out.v[i],i);
            if constexpr(audit){bill.affine++;bill.groups++;}
        }
    }
    int row(int i,const State& h,int& a,int& b,bool& ok){
        int v=Net::row(i,h,a,b,ok);
        if constexpr(audit)++bill.rows;
        emit(i,v);
        return v;
    }
};
// Same two sentinel flags as the optimized pull control from v1.0.
template<bool audit,class M> State polling(M &m,int T,Bill& bill){
    State x{},y{};bool f[N+2]={},g[N+2]={}; f[N]=g[N]=true;
    bool *old=f,*now=g;
    int a[N],b[N];
    for(int i=0;i<m.n;i++)a[i]=b[i]=N;
    State *src=&x,*dst=&y;
    for(int t=0;t<T;t++){
        bool changed=false;
        for(int i=0;i<m.n;i++){
            int v=(*src)[i];
            if(old[a[i]]||old[b[i]]){
                bool ok;int j,k;
                v=m.row(i,*src,j,k,ok);
                if constexpr(audit&&is_same_v<M,Net>)++bill.rows;
                a[i]=(!ok||j<0)?N:j;
                b[i]=k<0?a[i]:k;
                if(j<0)a[i]=b[i]=N+1;
            }
            now[i]=(v!=(*src)[i]);changed|=now[i];(*dst)[i]=v;
        }
        swap(src,dst);swap(old,now);if(!changed)break;
    }
    return *src;
}
template<int W,bool audit>
void terminal(const Params& p,const Sample& u,int T,int mode,const Weights<W>& bank,Answer<W>& out,Bill& bill){
    Emit<W,audit> m(p,u,bank,out,bill);
    Cost c;
    if(mode==Late||mode==LatePoll){
        Net& plain=m;
        if(mode==Late) {
            out.s=run<audit>(plain,T,SPAN,1,c);
            if constexpr(audit)bill.rows=c.updates;
        }else out.s=polling<audit>(plain,T,bill);
        for(int i=0;i<u.n;i++)m.emit(i,out.s[i]);
    }else if(mode==Poll)out.s=polling<audit>(m,T,bill);
    else out.s=run<false>(m,T,mode==Order?ORD:mode==Cert?CERT:SPAN,1,c);
}

// Vector follows the last head's largest weight, including on a weak vote.
// Descending rows implement a synchronous wave in place. All sources precede i.
template<int W,int B,bool audit>
void recurrent(const Params& p,const Sample& u,int T,int mode,const Weights<W>& bank,
               Answer<W>& out,Bill& bill,Answer<W>* path=nullptr){
    Net m(p,u.lines);
    int n=m.n;
    if(mode==Order)require(n==T,"ordered horizon");
    bool watch=mode==Poll||mode==Smart||mode==Unsafe;
    bool reuse=mode==Reuse||mode==Smart;
    int a[N],b[N],last[N];
    bool f[N+2]={},g[N+2]={};f[N]=g[N]=true;
    bool *old=f,*now=g;
    for(int i=0;i<n;i++){a[i]=b[i]=N;last[i]=-2;out.v[i].fill(0.f);}
    int begin=0;
    for(int t=0;t<T;t++){
        int lo=n,qty=0,pos[B];
        V<W> x[B],y[B];
        auto finish=[&](int q,const V<W>& v){
            bool symbol=now[q],feature=v!=out.v[q];
            if constexpr(audit)bill.vecOnly+=feature&&!symbol;
            if(feature&&mode!=Unsafe){now[q]=true;lo=min(lo,q);}
            out.v[q]=v;
        };
        fill(now,now+n,false);
        for(int r=n-1;r>=begin;r--){
            int i=mode==Order?n-1-r:r;
            if(watch&&!(old[a[i]]||old[b[i]]))continue;
            int j,k;bool ok;
            int z=m.row(i,out.s,j,k,ok);
            int src=k>=0?k:j;
            if constexpr(audit)bill.rows++;
            if(watch){
                a[i]=!ok?N:j<0?N+1:j;
                b[i]=k<0?a[i]:k;
            }
            if(z!=out.s[i]){now[i]=true;lo=min(i,lo);out.s[i]=z;}
            else if(reuse&&src==last[i]&&(src<0||!old[src]))continue;
            last[i]=src;
            if constexpr(audit)bill.affine++;
            pos[qty]=i;
            for(int c=0;c<W;c++)x[qty][c]=bank.embed[i][z][c]+(src<0?0.f:out.v[src][c]);
            if(++qty==B){
                bank.template multiply<B>(x,y,i);
                if constexpr(audit)bill.groups++;
                for(int l=0;l<B;l++)finish(pos[l],y[l]);
                qty=0;
            }
        }
        for(int l=0;l<qty;l++){
            bank.template multiply<1>(x+l,y+l,pos[l]);
            if constexpr(audit)bill.groups++;
            finish(pos[l],y[l]);
        }
        if constexpr(audit)if(path)path[t]=out;
        if(lo==n||mode==Order||(!watch&&mode!=Sweep&&lo==n-1)){
            if constexpr(audit)if(path)for(int z=t+1;z<T;z++)path[z]=out;
            break;
        }
        if(!watch&&mode!=Sweep)begin=lo+1;
        swap(old,now);
    }
}

// Dense, double-buffered reference. Never shortcuts a majority vote.
// Separate scalar dot products over columns, independent of the batched loop.
int fullread(const Book& v,int i,const State& s){
    int sum[D]={};
    for(int j=0;j<i;j++)sum[s[j]]+=v.w[j];
    return int(max_element(sum,sum+D)-sum);
}
template<int W>
void reference(const Params& p,const Sample& u,int T,bool carry,const Weights<W>& bank,Answer<W>* history){
    Net m(p,u.lines);Answer<W> start{};
    auto *h=&start;
    for(int t=0;t<T;t++){
        auto& to=history[t];
        for(int i=0;i<u.n;i++){
            const auto& r=m.rows[i];
            int z=r.value,src=-1;
            if(r.op){
                z=fullread(r.head,i,h->s);src=r.head.p;
                if(r.op==2){
                    auto& alt=m.get(i,z);src=alt.p;z=fullread(alt,i,h->s);
                }
            }
            to.s[i]=z;
            if(!carry&&t!=T-1)continue;
            for(int j=0;j<W;j++){
                float acc=0;
                for(int k=0;k<W;k++){
                    float x=bank.embed[i][z][k];
                    if(carry&&src>=0)x+=h->v[src][k];
                    acc+=x*bank.banks[0][k][j];
                }
                to.v[i][j]=max(0.f,acc);
            }
        }
        if(carry&&to.same(*h,u.n)){
            for(int j=t+1;j<T;j++)history[j]=to;
            break;
        }
        h=&to;
    }
}
template<int W,bool audit>
void execute(const Params& p,const Sample& s,int T,int mode,const Weights<W>& bank,
             int variant,Answer<W>& out,Bill& bill,Answer<W>* path=nullptr){
    if(variant==0)terminal<W,audit>(p,s,T,mode,bank,out,bill);
    else if constexpr(W>0){
        if(variant==4&&mode!=Order)recurrent<W,4,audit>(p,s,T,mode,bank,out,bill,path);
        else recurrent<W,1,audit>(p,s,T,mode,bank,out,bill,path);
    }else throw runtime_error("width");
}
struct Panel{int n,T;vector<const Sample*> items;};
string variantName(int variant){return variant==0?"emit":variant==4?"pack":variant==2?"bank":"carry";}
vector<int> methods(int T,int n,int variant,int W){
    vector<int> options=variant==0?vector<int>{Suf,Cert,Poll}:vector<int>{Suf,Poll,Reuse,Smart,Sweep};
    if(!variant&&W){options.push_back(Late);options.push_back(LatePoll);}
    if(n==T)options.push_back(Order);
    return options;
}
template<int W>
void verify(const Params& p,const Panel& u,const string& model,int variant){
    Weights<W> bank(variant==2);
    vector<int> ops=methods(u.T,u.n,variant,W);
    if(variant==1&&W==16)ops.push_back(Unsafe);
    auto truth=make_unique<Answer<W>[]>(u.T);
    auto trace=make_unique<Answer<W>[]>(u.T);
    for(auto s:u.items){
        reference(p,*s,u.T,variant!=0,bank,truth.get());
        auto& goal=truth[u.T-1];
        for(int mode:ops){
            Bill b,b2;
            Answer<W> out{},second{};
            execute<W,true>(p,*s,u.T,mode,bank,variant,out,b,trace.get());
            execute<W,false>(p,*s,u.T,mode,bank,variant,second,b2);
            require(out.same(second,u.n),"timed/audit mismatch");
            bool ok=out.same(goal,u.n);
            int first=0,bad=-1;
            if(variant&&mode!=Order){
                for(int t=0;t<u.T;t++)if(!trace[t].same(truth[t],u.n)){
                    first=t+1;
                    for(int i=0;i<u.n;i++)if(trace[t].v[i]!=truth[t].v[i]||trace[t].s[i]!=truth[t].s[i]){bad=i;break;}
                    break;
                }
            }
            if(mode!=Unsafe&&(!ok||first)){
                cerr<<model<<' '<<u.n<<' '<<u.T<<' '<<W<<' '<<variant<<' '<<labels[mode]<<' '<<s->k<<' '<<s->id<<" wave "<<first<<" row "<<bad<<'\n';
                throw runtime_error("reference mismatch");
            }
            require(goal.s==out.s,"scalar drift");
            cout<<model<<','<<u.n<<','<<u.T<<','<<s->k<<','<<s->id<<','<<W<<','<<variantName(variant)<<','<<labels[mode]<<','
                <<b.rows<<','<<b.affine<<','<<b.groups<<','<<b.vecOnly<<','<<first<<','<<bad<<','<<!ok<<','
                <<consume(out.s,u.n)<<','<<out.digest(u.n)<<','<<goal.digest(u.n)<<'\n';
        }
    }
}
thread_local U guardValue=0;
template<int W>
void measure(const Params& p,const Panel& u,const string& model,int variant,int reps,int seed){
    Weights<W> bank(variant==2);
    auto options=methods(u.T,u.n,variant,W);
    mt19937 g(seed);
    U expected=0;
    int loops=2;
    require(u.items.size()==96,"timing population");
    for(int r=-1;r<reps;r++){
        shuffle(options.begin(),options.end(),g);
        int rank=0;
        for(int mode:options){
            U checksum=0;
            auto startCpu=clock();
            auto start=Clock::now();
            for(int j=0;j<loops;j++)for(auto s:u.items){
                Bill dummy;Answer<W> out;
                execute<W,false>(p,*s,u.T,mode,bank,variant,out,dummy);
                checksum+=out.digest(u.n);
            }
            auto ns=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-start).count();
            auto cpu=clock()-startCpu;
            if(!expected)expected=checksum;
            require(expected==checksum,"clock mismatch");
            guardValue+=checksum;
            cout<<model<<','<<u.n<<','<<u.T<<','<<W<<','<<variantName(variant)<<','<<r<<','<<rank++<<','
                <<labels[mode]<<','<<loops*u.items.size()<<','<<ns<<','<<cpu<<','<<CLOCKS_PER_SEC<<','<<checksum<<'\n';
        }
    }
}
struct Task {string model;int n,t,w,v;};
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    if(argc!=7){cerr<<"bench|audit panel seed reps split splits\n";return 1;}
    bool audit=string(argv[1])=="audit";
    string family=argv[2];int seed=stoi(argv[3]),reps=stoi(argv[4]),part=stoi(argv[5]),parts=stoi(argv[6]);
    require((audit||string(argv[1])=="bench")&&part>=0&&part<parts&&reps>=1,"args");
    vector<Sample> data;Sample u;ifstream input("input/test.txt");
    while(input>>u.n>>u.k>>u.id){
        require((u.n==24||u.n==48||u.n==96)&&u.k>=0&&u.k<3&&u.id>=0&&u.id<192,"data");
        u.lines.resize(u.n);for(auto& s:u.lines)if(!(input>>s))throw runtime_error("truncated");
        if(u.id<32||family=="hold")data.push_back(u);
    }
    require(data.size()==(family=="hold"?1728:288),"size");
    vector<Task> tasks;
    for(string model:{"flat17","flat31","flat43","last17","last31","last43","line17","line31","line43"})
        for(int n:{24,48,96})for(int t:{5,n}){
            if(family=="smoke"&&(model!="line43"||n!=96))continue;
            if(family=="emit"||family=="smoke")for(int w:{0,8,16,32,64})tasks.push_back({model,n,t,w,0});
            if(family=="carry"||family=="smoke")for(int w:{16,32,64})tasks.push_back({model,n,t,w,1});
            if(family=="layout"||family=="smoke")for(int v:{2,4})tasks.push_back({model,n,t,64,v});
            if(family=="hold"&&audit)tasks.push_back({model,n,t,16,1});
        }
    require(tasks.size()>=unsigned(parts),"panel");
    mt19937 g(seed);
    shuffle(tasks.begin(),tasks.end(),g);
    if(audit)cout<<"model,n,T,k,id,width,variant,method,rows,affine,groups,vec_only,first_bad,row,wrong,symbol,checksum,truth\n";
    else cout<<"model,n,T,width,variant,rep,rank,method,requests,ns,cpu_tick,ticks_sec,checksum\n";
    for(size_t i=part;i<tasks.size();i+=parts){
        Task t=tasks[i];
        Panel batch{t.n,t.t,{}};
        for(auto &s:data)if(s.n==t.n)batch.items.push_back(&s);
        Params p("models/"+t.model+".txt");
        int s=int(g()&0x7fffffff);
        #define RUN(W) case W: if(audit)verify<W>(p,batch,t.model,t.v);else measure<W>(p,batch,t.model,t.v,reps,s); break
        switch(t.w){RUN(0);RUN(8);RUN(16);RUN(32);RUN(64);default:throw runtime_error("width");}
        #undef RUN
        cout.flush();
    }
    cerr<<"OK "<<argv[1]<<" "<<family<<" "<<seed<<" part "<<part<<"/"<<parts<<" guard "<<guardValue<<"\n";
}
