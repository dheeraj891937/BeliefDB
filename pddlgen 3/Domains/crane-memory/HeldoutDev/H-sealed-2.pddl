(define (problem ds2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    s x y - block
  )
  (:init
    (handempty c1)
    (sealed s)
    (ontable s t1)
    (clear s)
    (ontable x t2)
    (ontable y t2)
    (clear x)
    (clear y)
  )
  (:goal (and
    (on x s)
    (on y x)
  ))
)
