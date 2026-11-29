(define (problem df1)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 t3 - table
    a b - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (flagged t3)
    (ontable a t3)
    (clear a)
    (ontable b t1)
    (clear b)
  )
  (:goal (and
    (on a b)
  ))
)
